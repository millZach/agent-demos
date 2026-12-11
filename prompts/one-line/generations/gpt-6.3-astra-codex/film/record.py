"""Capture only the demonstration tab in real time. Requires Python, Playwright, Chrome, NumPy, SciPy and FFmpeg."""
from base64 import b64decode
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from queue import Queue
import subprocess, tempfile, threading, time, sys
from playwright.sync_api import sync_playwright
from soundtrack import soundtrack

root=Path(__file__).resolve().parent
site=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root.parent/'site'
fps=30
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
def stream(q,score):
    with subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','image2pipe','-vcodec','mjpeg',
            '-threads','1','-framerate',str(fps),'-i','pipe:0','-i',str(score),'-t','20',
            '-c:v','libx264','-preset','veryfast','-crf','17','-threads','2','-pix_fmt','yuv420p',
            '-vf','scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709',
            '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
            '-movflags','+faststart','-c:a','aac','-b:a','192k','-metadata','title=One line, five ways',
            str(site/'final.mp4')],stdin=subprocess.PIPE) as mux:
        while (jpeg:=q.get()) is not None:
            mux.stdin.write(jpeg)
        mux.stdin.close()
        assert mux.wait()==0
def take(page,cdp,score):
    q=Queue()
    writer=threading.Thread(target=stream,args=(q,score))
    writer.start()
    pending=[]
    def receive(event):
        pending.append((event['metadata']['timestamp'],event['data']))
        cdp.send('Page.screencastFrameAck',{'sessionId':event['sessionId']})
    cdp.on('Page.screencastFrame',receive)
    cdp.send('Page.startScreencast',{'format':'jpeg','quality':95,'everyNthFrame':1})
    page.wait_for_timeout(300)
    start=page.evaluate('startTake()')/1000
    print('Recording tab at 1920 × 1080')
    out=0
    previous=None
    samples=[]
    started=time.perf_counter()
    while time.perf_counter()-started<20.22:
        page.wait_for_timeout(14)
        while pending:
            stamp,payload=pending.pop(0)
            slot=round((stamp-start)*fps)
            if slot<0:
                previous=b64decode(payload)
                continue
            if slot>fps*20:continue
            samples.append(slot)
            while out<slot and previous:
                q.put(previous);out+=1
            previous=b64decode(payload)
    cdp.send('Page.stopScreencast')
    if previous is not None:
        for _ in range(out,fps*20):q.put(previous)
    q.put(None)
    writer.join()
    print('Captured',len(samples),'tab frames across',len(set(samples)),'of 600 time slots')
    print('Ten longest gaps, in frames',sorted([b-a for a,b in zip(samples,samples[1:])],reverse=True)[:10])
    assert len(samples)>100 and (site/'final.mp4').exists()
with tempfile.TemporaryDirectory() as tmp, ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(site))) as http:
    threading.Thread(target=http.serve_forever,daemon=True).start()
    with sync_playwright() as driver:
        browser=driver.chromium.launch(channel='chrome',args=['--disable-gpu'])
        page=browser.new_page(viewport=dict(width=1920,height=1080))
        page.on('pageerror',lambda error:print('Page error',error))
        page.goto('http://127.0.0.1:'+str(http.server_port)+'/',wait_until='networkidle')
        page.evaluate('document.fonts.ready')
        page.add_script_tag(path=str(root/'tour.js'))
        score=Path(tmp)/'score.wav'
        notes=page.evaluate('cueNotes')
        print('Score',notes)
        soundtrack(notes,score)
        take(page,page.context.new_cdp_session(page),score)
        browser.close()
    http.shutdown()

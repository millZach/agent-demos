"""Capture Vespera in deterministic time steps. Requires Chromium, Playwright and FFmpeg."""
from argparse import ArgumentParser
from base64 import b64decode
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import shutil
from subprocess import Popen, PIPE
import sys
import threading
from time import monotonic
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
output = root / 'out'
output.mkdir(exist_ok=True)
ap = ArgumentParser()
ap.add_argument('--width', type=int, default=1920)
ap.add_argument('--fps', type=int, default=60)
ap.add_argument('--crf', type=int, default=16)
ap.add_argument('--shots', nargs='+', type=float)
ap.add_argument('--frames', type=int)
ap.add_argument('--first', type=int, default=0)
ap.add_argument('--file', default='vespera.mp4')
ap.add_argument('--check-live', action='store_true')
args = ap.parse_args()
w, h = args.width, args.width * 9 // 16

class Serve(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map,'.js':'text/javascript'}
    def do_POST(self):
        if self.path != '/frame' or not hasattr(self.server, 'sink'):
            return self.send_error(404)
        data = self.rfile.read(int(self.headers['Content-Length']))
        if not data.startswith(b'\xff\xd8') or not data.endswith(b'\xff\xd9'):
            return self.send_error(400)
        self.server.sink.write(data)
        self.send_response(204)
        self.end_headers()

    def log_message(self,*args):
        pass

def render():
    cmd = ['ffmpeg','-nostdin','-y','-loglevel','error','-threads','3','-filter_threads','3','-f','image2pipe','-vcodec','mjpeg',
        '-framerate',str(args.fps),'-i','pipe:0','-vf',
        'scale=in_range=pc:in_color_matrix=bt601:out_range=tv:out_color_matrix=bt709,format=yuv420p',
        '-c:v','libx264','-crf',str(args.crf),'-preset','fast','-threads','6',
        '-x264-params','rc-lookahead=14:sync-lookahead=2','-colorspace','bt709',
        '-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(output/args.file)]
    args_chrome = ['--enable-gpu','--ignore-gpu-blocklist','--disable-dev-shm-usage',
        '--disable-background-timer-throttling','--disable-renderer-backgrounding']
    if sys.platform == 'win32':
        launch = {'channel':'msedge'}
        args_chrome.extend(['--use-angle=d3d11','--force_high_performance_gpu'])
    else:
        launch = {'executable_path':os.getenv('CHROME_PATH') or shutil.which('chromium') or shutil.which('google-chrome-stable')}
        backend = os.getenv('ANGLE', 'vulkan')
        args_chrome += ['--use-angle='+backend,'--use-gl=angle']
        if backend=='vulkan':
            args_chrome += ['--enable-features=Vulkan']
    ThreadingHTTPServer.request_queue_size = 64
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Serve,directory=str(root/'film'))) as server, sync_playwright() as pw:
        print('Capture PID',os.getpid(), flush=True)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        browser = pw.chromium.launch(headless=True,args=args_chrome,**launch)
        p = browser.new_page(viewport={'width':w,'height':h})
        errors=[]
        def log(msg):
            print(msg,flush=True)
            errors.append(str(msg))
        p.on('pageerror',log)
        p.on('console',lambda x: log(x.text) if x.type=='error' else print(x.text[:280],flush=True))
        url = 'http://127.0.0.1:%d/index.html'%server.server_port
        p.goto(url+('' if args.check_live else '?capture&w='+str(w)),timeout=60000)
        if errors:
            raise RuntimeError(errors[0])
        p.wait_for_function('window.vespera?.ready',timeout=30000)
        gpu = p.evaluate('vespera.gpu')
        print(gpu,flush=True)
        if 'swiftshader' in gpu.lower() or 'llvmpipe' in gpu.lower():
            raise RuntimeError('Hardware acceleration unavailable')
        def grab(time):
            s=p.evaluate("""t=>{vespera.frame(t); return document.querySelector('canvas').toDataURL('image/jpeg',.986)}""",time)
            if errors or len(s)<1200:
                raise RuntimeError(errors[0] if errors else 'invalid frame')
            return b64decode(s.split(',',1)[1])
        if args.check_live:
            p.wait_for_timeout(480)
            p.keyboard.press('Space')
            p.keyboard.press('Home')
            p.screenshot(path=output/'live.png')
            a=p.evaluate('vespera.camera.position.toArray()')
            p.keyboard.press('ArrowRight')
            b=p.evaluate('vespera.camera.position.toArray()')
            assert a!=b
            p.mouse.click(120,120)
            p.wait_for_timeout(400)
            assert p.evaluate('vespera.camera.position.toArray()')!=b
            print('live playback, pause, reset, seek, resume verified',flush=True)
        elif args.shots:
            for at in args.shots:
                t=monotonic()
                (output/('v%05.2f.jpg'%at)).write_bytes(grab(at))
                print(at,round(monotonic()-t,3),p.evaluate('vespera.info.triangles'),flush=True)
        else:
            count=args.frames or int(args.fps*p.evaluate('vespera.duration'))-args.first
            if count<=0 or args.first<0:
                raise ValueError('Invalid capture interval')
            enc=Popen(cmd,stdin=PIPE)
            print('Encoder PID',enc.pid,flush=True)
            start=monotonic()
            try:
                server.sink=enc.stdin
                # Keep the readback in binary, in order, with at most one outstanding upload.
                for i in range(0,count,60):
                    # Chromium can retain the uploaded blobs for the life of a page.
                    # Start a fresh browser before its blob storage budget is exhausted.
                    if i and i%(120 if w>=3000 else 240)==0:
                        browser.close()
                        browser=pw.chromium.launch(headless=True,args=args_chrome,**launch)
                        p=browser.new_page(viewport={'width':w,'height':h})
                        p.on('pageerror',log)
                        p.on('console',lambda x: log(x.text) if x.type=='error' else None)
                        p.goto(url+'?capture&w='+str(w),timeout=60000)
                        p.wait_for_function('window.vespera?.ready',timeout=30000)
                        if p.evaluate('vespera.gpu')!=gpu:
                            raise RuntimeError('Graphics adapter changed during capture')
                    end=min(i+60,count)
                    p.evaluate('''async ([start,end,fps])=>{
                        const canvas=document.querySelector('canvas');
                        let pending=Promise.resolve();
                        for(let f=start;f<end;f++){
                            vespera.frame(f/fps);
                            const bytes=await new Promise(done=>canvas.toBlob(done,'image/jpeg',.986));
                            await pending;
                            pending=fetch('/frame',{method:'POST',body:await bytes.arrayBuffer()}).then(r=>{
                                if(!r.ok)throw Error('Frame sink failed');
                            });
                        }
                        await pending;
                    }''',[args.first+i,args.first+end,args.fps])
                    if errors:
                        raise RuntimeError(errors[0])
                    print('%d/%d, %.3f s/frame'%(end,count,(monotonic()-start)/end),flush=True)
            finally:
                enc.stdin.close()
                if enc.wait()!=0:
                    raise RuntimeError('FFmpeg failed')
            print('Rendered', count, 'frames in',round(monotonic()-start,2),'seconds',flush=True)
        browser.close()
        server.shutdown()
        assert not errors,errors[:1]

if __name__=='__main__':
    render()

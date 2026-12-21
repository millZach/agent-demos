import subprocess,numpy as np, json
for file in ['Hanagasumi-4K.mp4','final.mp4']:
    data=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',file]))
    v,a=data['streams']
    assert all(float(st['duration'])==20.0 and float(st['start_time'])==0.0 for st in (v,a))
    assert v['r_frame_rate']=='48/1' and int(v['nb_frames'])==960
    assert a['channels']==2 and int(a['sample_rate'])==48000
    pixels=subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',file,'-an','-vf','scale=288:162:flags=area,format=gray','-f','rawvideo','-'])
    f=np.frombuffer(pixels,np.uint8).reshape(960,162,288)
    movement=np.mean(np.abs(np.diff(f.astype(np.int16),axis=0)),axis=(1,2))
    print(file,'min/max luma',f.mean(axis=(1,2)).min(),f.mean(axis=(1,2)).max(),'duplicate frames',(movement==0).sum(),'top cuts',sorted((np.argsort(-movement)[:4]+1).tolist()))
    assert (movement>0).all() and f.mean(axis=(1,2)).min()>15
    assert sorted((np.argsort(-movement)[:4]+1).tolist())==[210,420,570,750]
    track=subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',file,'-vn','-f','f32le','-'])
    s=np.frombuffer(track,np.float32).reshape(-1,2)
    print('audio samples',len(s),'peak',np.abs(s).max(),'RMS',np.sqrt(np.mean(s**2)))
    assert np.abs(s).max()<1. and abs(len(s)-960000)<=1024

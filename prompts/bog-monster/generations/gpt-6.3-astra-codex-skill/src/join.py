p='paint.py';s=open(p).read()
s=s.replace("   base+=col([3,3,1])","   base+=col([1,1,-3])")
s=s.replace('   rr+=.08*sm((82-z)/19)','   rr+=.165*sm((82-z)/19)')
s=s.replace("  color=base+scalar(val+brush*1.43",'''  if tag in ('arm','torso','leg'):base-=col([1,2,7])
  if tag=='leg':
   base-=scalar(10*thigh)
   base+=scalar(9*sm((z-542)/51))
  if tag=='foot':
   base+=scalar(14*sm((y-580)/54)*sm((721-y)/38))
   base+=col([1,2,4])
  if tag=='hand':
   base+=scalar(15*sm((457-z)/22)*palm-24*sm((x-207)/17)*sm((472-z)/21))
   base+=col([-5,-2,0])
  if tag in ('torso','chin'):
   window=sm((y-546)/24)*sm((615-y)/32)*sm((z-91)/29)*sm((72-ax)/24)
   neckcolor=mix([76,63,39],[122,101,65],sm((z-115)/41))
   neckcolor+=scalar(9*mar+4.3*large+8.6*bell((np.sin((ax+.57*z+.58*mar)*.32)-.26)/.41))
   base=mix(base,neckcolor,window);val*=1-window*.4
  color=base+scalar(val+brush*1.43''')
s=s.replace('   if tag==\'knee\':base+=col([16,12,5])',"""   base-=col([2,2,5])
   if tag=='knee':base+=col([16,12,5])""")
s=s.replace('   relief*=1.45;rr-=.045','   relief*=1.45;rr-=.045;val+=9;base+=col([6,4,-6])')
s=s.replace('    val+=14*np.cos(26*u', '    val+=8+14*np.cos(26*u')
open(p,'w').write(s)
p='build.py';s=open(p).read().replace("os.path.abspath('final/bog.glb')","os.path.abspath('stress.glb' if 'stress' in args else 'final/bog.glb')");open(p,'w').write(s)
p='deliver.py';s=open(p).read().replace("(49,'Clench')","(47,'Clench')").replace("viewport()\nscene.frame_set(0)","viewport()\nscene.frame_end=39\nscene.frame_set(0)")
open(p,'w').write(s+"\nif 'qa' in args:exec(open('stress.py').read())\n")

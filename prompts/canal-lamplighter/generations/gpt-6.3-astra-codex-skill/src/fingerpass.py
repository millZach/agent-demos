# Character's left hand from just below plus a reverse view of the right.
for s,l in [(1,'L'),(-1,'R')]:
 for i in [1,13,14,15,16,17,18,19,20,21,33,35,37,39,41,53,55,57,59,61]:
  change(gestures,i)
  render(f'test{l}{i}',V(s*174,-19,385),109,s*(24 if s==1 else 217),-19,(428,428))
 for i in [1,21,41,61]:
  change(gestures,i)
  for j,ang in enumerate([-43,9,75,132,172,228,285]):
   render(f'pose{l}{i}at{j}',V(s*174,-22,387),112,s*ang, -37,(465,465))


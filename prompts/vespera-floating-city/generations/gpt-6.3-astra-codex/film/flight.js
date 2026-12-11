import {V} from './forms.js';
export const duration=54;
// Seconds, eye, point of interest, vertical field of view and bank in degrees.
const marks=[
    [0,   205,170,337,    0,-3,0,     30.4,0],
    [4,    65,155,380,    0,-3,0,     30.4,-.4],
    [7,   -43,122,328,   -2,2,0,      32,-.6],
    [10,  -72,64,222,    -4,13,6,     36,.5],
    [13,  -42,25,137,    -7,14,24,    44,1.65],
    [16,   -9,11,91,    -10,11,38,    54,1.15],
    [19,  3.1,6.7,63,   -11,9.2,37,   59,-1],
    [21,    7,4.6,48,     5,6.7,22,   61,-2],
    [23,  8.5,3.7,34,   10,6.9,6,     61,-.6],
    [25,  4.5,6.1,23,    22,14,2,     63,1.4],
    [26.4,-.6,9.1,15,    24,17,-2,    63,2],
    [29,   -6,12,-6,     4,13,-35,    61,-1],
    [31, -9.6,15,-23,    7,11,-48,    60,-2.5],
    [32.5,-10,18,-36,   16,10,-52,    59,-2.5],
    [34,  -10,24,-50,   20,10,-46,    58,-2],
    [36,  -10,38,-66,   16,14,-36,    56,-1],
    [38,  -14,53,-78,    5,24,-9,     51,0],
    [40,  -26,65,-74,  -17,53,-5,     50,1.4],
    [42,  -51,70,-56,  -25,67,-4,     52,2],
    [44,  -75,75,-24,  -21,66,-3,     51,1.6],
    [46, -108,83,16,   -15,55,-3,     46,-.4],
    [48, -159,101,84,   -7,26,0,      39,-1.2],
    [51, -172,145,256,  -2,5,0,       33,-.5],
    [54, -109,163,377,   0,-3,0,      30.4,0]
];
function slope(i,j){
    const a=marks[Math.max(0,i-1)], b=marks[Math.min(i+1,marks.length-1)];
    return (b[j]-a[j])/(b[0]-a[0])*(i===0?.43:i===marks.length-1?.04:1);
}
export function flight(camera,t,aspect){
    let i=0;
    while(i<marks.length-2&&t>marks[i+1][0])i++;
    const a=marks[i],b=marks[i+1],dt=b[0]-a[0];
    const f=(t-a[0])/dt, u=1-f;
    const at=j=>a[j]*u*u*(1+2*f)+b[j]*f*f*(1+2*u)+dt*f*u*(slope(i,j)*u-slope(i+1,j)*f);
    camera.position.set(at(1),at(2),at(3));
    camera.up.set(0,1,0);
    camera.lookAt(V(at(4),at(5),at(6)));
    camera.rotateZ(at(8)*Math.PI/180);
    camera.fov=at(7);camera.aspect=aspect;
    camera.near=Math.min(3.5,.22+Math.max(0,camera.position.length()-119)*.015);
    camera.updateProjectionMatrix();camera.updateMatrixWorld();
}

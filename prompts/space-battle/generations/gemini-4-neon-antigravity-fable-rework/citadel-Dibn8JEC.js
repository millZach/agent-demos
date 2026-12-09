/**
 * @license
 * Copyright 2010-2024 Three.js Authors
 * SPDX-License-Identifier: MIT
 */const rx=2;const ax=1,cx=2;const lx=2;const ux=5,dx=100;const hx=201;const fx=4;const px=1006;const mx=1016;const gx="",Ai="srgb",ar="srgb-linear",Sc="linear",Ee="srgb";const _x=35048,zu="300 es";class mr{addEventListener(t,e){this._listeners===void 0&&(this._listeners={});const n=this._listeners;n[t]===void 0&&(n[t]=[]),n[t].indexOf(e)===-1&&n[t].push(e)}hasEventListener(t,e){if(this._listeners===void 0)return!1;const n=this._listeners;return n[t]!==void 0&&n[t].indexOf(e)!==-1}removeEventListener(t,e){if(this._listeners===void 0)return;const s=this._listeners[t];if(s!==void 0){const o=s.indexOf(e);o!==-1&&s.splice(o,1)}}dispatchEvent(t){if(this._listeners===void 0)return;const n=this._listeners[t.type];if(n!==void 0){t.target=this;const s=n.slice(0);for(let o=0,a=s.length;o<a;o++)s[o].call(this,t);t.target=null}}}const Sn=["00","01","02","03","04","05","06","07","08","09","0a","0b","0c","0d","0e","0f","10","11","12","13","14","15","16","17","18","19","1a","1b","1c","1d","1e","1f","20","21","22","23","24","25","26","27","28","29","2a","2b","2c","2d","2e","2f","30","31","32","33","34","35","36","37","38","39","3a","3b","3c","3d","3e","3f","40","41","42","43","44","45","46","47","48","49","4a","4b","4c","4d","4e","4f","50","51","52","53","54","55","56","57","58","59","5a","5b","5c","5d","5e","5f","60","61","62","63","64","65","66","67","68","69","6a","6b","6c","6d","6e","6f","70","71","72","73","74","75","76","77","78","79","7a","7b","7c","7d","7e","7f","80","81","82","83","84","85","86","87","88","89","8a","8b","8c","8d","8e","8f","90","91","92","93","94","95","96","97","98","99","9a","9b","9c","9d","9e","9f","a0","a1","a2","a3","a4","a5","a6","a7","a8","a9","aa","ab","ac","ad","ae","af","b0","b1","b2","b3","b4","b5","b6","b7","b8","b9","ba","bb","bc","bd","be","bf","c0","c1","c2","c3","c4","c5","c6","c7","c8","c9","ca","cb","cc","cd","ce","cf","d0","d1","d2","d3","d4","d5","d6","d7","d8","d9","da","db","dc","dd","de","df","e0","e1","e2","e3","e4","e5","e6","e7","e8","e9","ea","eb","ec","ed","ee","ef","f0","f1","f2","f3","f4","f5","f6","f7","f8","f9","fa","fb","fc","fd","fe","ff"];let Hu=1234567;const qr=Math.PI/180,cr=180/Math.PI;function Ms(){const i=Math.random()*4294967295|0,t=Math.random()*4294967295|0,e=Math.random()*4294967295|0,n=Math.random()*4294967295|0;return(Sn[i&255]+Sn[i>>8&255]+Sn[i>>16&255]+Sn[i>>24&255]+"-"+Sn[t&255]+Sn[t>>8&255]+"-"+Sn[t>>16&15|64]+Sn[t>>24&255]+"-"+Sn[e&63|128]+Sn[e>>8&255]+"-"+Sn[e>>16&255]+Sn[e>>24&255]+Sn[n&255]+Sn[n>>8&255]+Sn[n>>16&255]+Sn[n>>24&255]).toLowerCase()}function ae(i,t,e){return Math.max(t,Math.min(e,i))}function pu(i,t){return(i%t+t)%t}function Hf(i,t,e,n,s){return n+(i-t)*(s-n)/(e-t)}function kf(i,t,e){return i!==t?(e-i)/(t-i):0}function $r(i,t,e){return(1-e)*i+e*t}function Vf(i,t,e,n){return $r(i,t,1-Math.exp(-e*n))}function Wf(i,t=1){return t-Math.abs(pu(i,t*2)-t)}function Yf(i,t,e){return i<=t?0:i>=e?1:(i=(i-t)/(e-t),i*i*(3-2*i))}function Kf(i,t,e){return i<=t?0:i>=e?1:(i=(i-t)/(e-t),i*i*i*(i*(i*6-15)+10))}function Xf(i,t){return i+Math.floor(Math.random()*(t-i+1))}function qf(i,t){return i+Math.random()*(t-i)}function $f(i){return i*(.5-Math.random())}function Zf(i){i!==void 0&&(Hu=i);let t=Hu+=1831565813;return t=Math.imul(t^t>>>15,t|1),t^=t+Math.imul(t^t>>>7,t|61),((t^t>>>14)>>>0)/4294967296}function Qf(i){return i*qr}function jf(i){return i*cr}function Jf(i){return(i&i-1)===0&&i!==0}function t0(i){return Math.pow(2,Math.ceil(Math.log(i)/Math.LN2))}function e0(i){return Math.pow(2,Math.floor(Math.log(i)/Math.LN2))}function n0(i,t,e,n,s){const o=Math.cos,a=Math.sin,r=o(e/2),c=a(e/2),l=o((t+n)/2),u=a((t+n)/2),d=o((t-n)/2),f=a((t-n)/2),h=o((n-t)/2),p=a((n-t)/2);switch(s){case"XYX":i.set(r*u,c*d,c*f,r*l);break;case"YZY":i.set(c*f,r*u,c*d,r*l);break;case"ZXZ":i.set(c*d,c*f,r*u,r*l);break;case"XZX":i.set(r*u,c*p,c*h,r*l);break;case"YXY":i.set(c*h,r*u,c*p,r*l);break;case"ZYZ":i.set(c*p,c*h,r*u,r*l);break;default:console.warn("THREE.MathUtils: .setQuaternionFromProperEuler() encountered an unknown order: "+s)}}function Hi(i,t){switch(t.constructor){case Float32Array:return i;case Uint32Array:return i/4294967295;case Uint16Array:return i/65535;case Uint8Array:return i/255;case Int32Array:return Math.max(i/2147483647,-1);case Int16Array:return Math.max(i/32767,-1);case Int8Array:return Math.max(i/127,-1);default:throw new Error("Invalid component type.")}}function Ae(i,t){switch(t.constructor){case Float32Array:return i;case Uint32Array:return Math.round(i*4294967295);case Uint16Array:return Math.round(i*65535);case Uint8Array:return Math.round(i*255);case Int32Array:return Math.round(i*2147483647);case Int16Array:return Math.round(i*32767);case Int8Array:return Math.round(i*127);default:throw new Error("Invalid component type.")}}const Vs={DEG2RAD:qr,RAD2DEG:cr,generateUUID:Ms,clamp:ae,euclideanModulo:pu,mapLinear:Hf,inverseLerp:kf,lerp:$r,damp:Vf,pingpong:Wf,smoothstep:Yf,smootherstep:Kf,randInt:Xf,randFloat:qf,randFloatSpread:$f,seededRandom:Zf,degToRad:Qf,radToDeg:jf,isPowerOfTwo:Jf,ceilPowerOfTwo:t0,floorPowerOfTwo:e0,setQuaternionFromProperEuler:n0,normalize:Ae,denormalize:Hi};class bt{constructor(t=0,e=0){bt.prototype.isVector2=!0,this.x=t,this.y=e}get width(){return this.x}set width(t){this.x=t}get height(){return this.y}set height(t){this.y=t}set(t,e){return this.x=t,this.y=e,this}setScalar(t){return this.x=t,this.y=t,this}setX(t){return this.x=t,this}setY(t){return this.y=t,this}setComponent(t,e){switch(t){case 0:this.x=e;break;case 1:this.y=e;break;default:throw new Error("index is out of range: "+t)}return this}getComponent(t){switch(t){case 0:return this.x;case 1:return this.y;default:throw new Error("index is out of range: "+t)}}clone(){return new this.constructor(this.x,this.y)}copy(t){return this.x=t.x,this.y=t.y,this}add(t){return this.x+=t.x,this.y+=t.y,this}addScalar(t){return this.x+=t,this.y+=t,this}addVectors(t,e){return this.x=t.x+e.x,this.y=t.y+e.y,this}addScaledVector(t,e){return this.x+=t.x*e,this.y+=t.y*e,this}sub(t){return this.x-=t.x,this.y-=t.y,this}subScalar(t){return this.x-=t,this.y-=t,this}subVectors(t,e){return this.x=t.x-e.x,this.y=t.y-e.y,this}multiply(t){return this.x*=t.x,this.y*=t.y,this}multiplyScalar(t){return this.x*=t,this.y*=t,this}divide(t){return this.x/=t.x,this.y/=t.y,this}divideScalar(t){return this.multiplyScalar(1/t)}applyMatrix3(t){const e=this.x,n=this.y,s=t.elements;return this.x=s[0]*e+s[3]*n+s[6],this.y=s[1]*e+s[4]*n+s[7],this}min(t){return this.x=Math.min(this.x,t.x),this.y=Math.min(this.y,t.y),this}max(t){return this.x=Math.max(this.x,t.x),this.y=Math.max(this.y,t.y),this}clamp(t,e){return this.x=ae(this.x,t.x,e.x),this.y=ae(this.y,t.y,e.y),this}clampScalar(t,e){return this.x=ae(this.x,t,e),this.y=ae(this.y,t,e),this}clampLength(t,e){const n=this.length();return this.divideScalar(n||1).multiplyScalar(ae(n,t,e))}floor(){return this.x=Math.floor(this.x),this.y=Math.floor(this.y),this}ceil(){return this.x=Math.ceil(this.x),this.y=Math.ceil(this.y),this}round(){return this.x=Math.round(this.x),this.y=Math.round(this.y),this}roundToZero(){return this.x=Math.trunc(this.x),this.y=Math.trunc(this.y),this}negate(){return this.x=-this.x,this.y=-this.y,this}dot(t){return this.x*t.x+this.y*t.y}cross(t){return this.x*t.y-this.y*t.x}lengthSq(){return this.x*this.x+this.y*this.y}length(){return Math.sqrt(this.x*this.x+this.y*this.y)}manhattanLength(){return Math.abs(this.x)+Math.abs(this.y)}normalize(){return this.divideScalar(this.length()||1)}angle(){return Math.atan2(-this.y,-this.x)+Math.PI}angleTo(t){const e=Math.sqrt(this.lengthSq()*t.lengthSq());if(e===0)return Math.PI/2;const n=this.dot(t)/e;return Math.acos(ae(n,-1,1))}distanceTo(t){return Math.sqrt(this.distanceToSquared(t))}distanceToSquared(t){const e=this.x-t.x,n=this.y-t.y;return e*e+n*n}manhattanDistanceTo(t){return Math.abs(this.x-t.x)+Math.abs(this.y-t.y)}setLength(t){return this.normalize().multiplyScalar(t)}lerp(t,e){return this.x+=(t.x-this.x)*e,this.y+=(t.y-this.y)*e,this}lerpVectors(t,e,n){return this.x=t.x+(e.x-t.x)*n,this.y=t.y+(e.y-t.y)*n,this}equals(t){return t.x===this.x&&t.y===this.y}fromArray(t,e=0){return this.x=t[e],this.y=t[e+1],this}toArray(t=[],e=0){return t[e]=this.x,t[e+1]=this.y,t}fromBufferAttribute(t,e){return this.x=t.getX(e),this.y=t.getY(e),this}rotateAround(t,e){const n=Math.cos(e),s=Math.sin(e),o=this.x-t.x,a=this.y-t.y;return this.x=o*n-a*s+t.x,this.y=o*s+a*n+t.y,this}random(){return this.x=Math.random(),this.y=Math.random(),this}*[Symbol.iterator](){yield this.x,yield this.y}}class ie{constructor(t,e,n,s,o,a,r,c,l){ie.prototype.isMatrix3=!0,this.elements=[1,0,0,0,1,0,0,0,1],t!==void 0&&this.set(t,e,n,s,o,a,r,c,l)}set(t,e,n,s,o,a,r,c,l){const u=this.elements;return u[0]=t,u[1]=s,u[2]=r,u[3]=e,u[4]=o,u[5]=c,u[6]=n,u[7]=a,u[8]=l,this}identity(){return this.set(1,0,0,0,1,0,0,0,1),this}copy(t){const e=this.elements,n=t.elements;return e[0]=n[0],e[1]=n[1],e[2]=n[2],e[3]=n[3],e[4]=n[4],e[5]=n[5],e[6]=n[6],e[7]=n[7],e[8]=n[8],this}extractBasis(t,e,n){return t.setFromMatrix3Column(this,0),e.setFromMatrix3Column(this,1),n.setFromMatrix3Column(this,2),this}setFromMatrix4(t){const e=t.elements;return this.set(e[0],e[4],e[8],e[1],e[5],e[9],e[2],e[6],e[10]),this}multiply(t){return this.multiplyMatrices(this,t)}premultiply(t){return this.multiplyMatrices(t,this)}multiplyMatrices(t,e){const n=t.elements,s=e.elements,o=this.elements,a=n[0],r=n[3],c=n[6],l=n[1],u=n[4],d=n[7],f=n[2],h=n[5],p=n[8],_=s[0],m=s[3],g=s[6],S=s[1],x=s[4],M=s[7],I=s[2],P=s[5],U=s[8];return o[0]=a*_+r*S+c*I,o[3]=a*m+r*x+c*P,o[6]=a*g+r*M+c*U,o[1]=l*_+u*S+d*I,o[4]=l*m+u*x+d*P,o[7]=l*g+u*M+d*U,o[2]=f*_+h*S+p*I,o[5]=f*m+h*x+p*P,o[8]=f*g+h*M+p*U,this}multiplyScalar(t){const e=this.elements;return e[0]*=t,e[3]*=t,e[6]*=t,e[1]*=t,e[4]*=t,e[7]*=t,e[2]*=t,e[5]*=t,e[8]*=t,this}determinant(){const t=this.elements,e=t[0],n=t[1],s=t[2],o=t[3],a=t[4],r=t[5],c=t[6],l=t[7],u=t[8];return e*a*u-e*r*l-n*o*u+n*r*c+s*o*l-s*a*c}invert(){const t=this.elements,e=t[0],n=t[1],s=t[2],o=t[3],a=t[4],r=t[5],c=t[6],l=t[7],u=t[8],d=u*a-r*l,f=r*c-u*o,h=l*o-a*c,p=e*d+n*f+s*h;if(p===0)return this.set(0,0,0,0,0,0,0,0,0);const _=1/p;return t[0]=d*_,t[1]=(s*l-u*n)*_,t[2]=(r*n-s*a)*_,t[3]=f*_,t[4]=(u*e-s*c)*_,t[5]=(s*o-r*e)*_,t[6]=h*_,t[7]=(n*c-l*e)*_,t[8]=(a*e-n*o)*_,this}transpose(){let t;const e=this.elements;return t=e[1],e[1]=e[3],e[3]=t,t=e[2],e[2]=e[6],e[6]=t,t=e[5],e[5]=e[7],e[7]=t,this}getNormalMatrix(t){return this.setFromMatrix4(t).invert().transpose()}transposeIntoArray(t){const e=this.elements;return t[0]=e[0],t[1]=e[3],t[2]=e[6],t[3]=e[1],t[4]=e[4],t[5]=e[7],t[6]=e[2],t[7]=e[5],t[8]=e[8],this}setUvTransform(t,e,n,s,o,a,r){const c=Math.cos(o),l=Math.sin(o);return this.set(n*c,n*l,-n*(c*a+l*r)+a+t,-s*l,s*c,-s*(-l*a+c*r)+r+e,0,0,1),this}scale(t,e){return this.premultiply(kc.makeScale(t,e)),this}rotate(t){return this.premultiply(kc.makeRotation(-t)),this}translate(t,e){return this.premultiply(kc.makeTranslation(t,e)),this}makeTranslation(t,e){return t.isVector2?this.set(1,0,t.x,0,1,t.y,0,0,1):this.set(1,0,t,0,1,e,0,0,1),this}makeRotation(t){const e=Math.cos(t),n=Math.sin(t);return this.set(e,-n,0,n,e,0,0,0,1),this}makeScale(t,e){return this.set(t,0,0,0,e,0,0,0,1),this}equals(t){const e=this.elements,n=t.elements;for(let s=0;s<9;s++)if(e[s]!==n[s])return!1;return!0}fromArray(t,e=0){for(let n=0;n<9;n++)this.elements[n]=t[n+e];return this}toArray(t=[],e=0){const n=this.elements;return t[e]=n[0],t[e+1]=n[1],t[e+2]=n[2],t[e+3]=n[3],t[e+4]=n[4],t[e+5]=n[5],t[e+6]=n[6],t[e+7]=n[7],t[e+8]=n[8],t}clone(){return new this.constructor().fromArray(this.elements)}}const kc=new ie;function Yh(i){for(let t=i.length-1;t>=0;--t)if(i[t]>=65535)return!0;return!1}function yc(i){return document.createElementNS("http://www.w3.org/1999/xhtml",i)}function i0(){const i=yc("canvas");return i.style.display="block",i}const ku={};function qo(i){i in ku||(ku[i]=!0,console.warn(i))}function s0(i,t,e){return new Promise(function(n,s){function o(){switch(i.clientWaitSync(t,i.SYNC_FLUSH_COMMANDS_BIT,0)){case i.WAIT_FAILED:s();break;case i.TIMEOUT_EXPIRED:setTimeout(o,e);break;default:n()}}setTimeout(o,e)})}function o0(i){const t=i.elements;t[2]=.5*t[2]+.5*t[3],t[6]=.5*t[6]+.5*t[7],t[10]=.5*t[10]+.5*t[11],t[14]=.5*t[14]+.5*t[15]}function r0(i){const t=i.elements;t[11]===-1?(t[10]=-t[10]-1,t[14]=-t[14]):(t[10]=-t[10],t[14]=-t[14]+1)}const Vu=new ie().set(.4123908,.3575843,.1804808,.212639,.7151687,.0721923,.0193308,.1191948,.9505322),Wu=new ie().set(3.2409699,-1.5373832,-.4986108,-.9692436,1.8759675,.0415551,.0556301,-.203977,1.0569715);function a0(){const i={enabled:!0,workingColorSpace:ar,spaces:{},convert:function(s,o,a){return this.enabled===!1||o===a||!o||!a||(this.spaces[o].transfer===Ee&&(s.r=Ss(s.r),s.g=Ss(s.g),s.b=Ss(s.b)),this.spaces[o].primaries!==this.spaces[a].primaries&&(s.applyMatrix3(this.spaces[o].toXYZ),s.applyMatrix3(this.spaces[a].fromXYZ)),this.spaces[a].transfer===Ee&&(s.r=ir(s.r),s.g=ir(s.g),s.b=ir(s.b))),s},fromWorkingColorSpace:function(s,o){return this.convert(s,this.workingColorSpace,o)},toWorkingColorSpace:function(s,o){return this.convert(s,o,this.workingColorSpace)},getPrimaries:function(s){return this.spaces[s].primaries},getTransfer:function(s){return s===""?Sc:this.spaces[s].transfer},getLuminanceCoefficients:function(s,o=this.workingColorSpace){return s.fromArray(this.spaces[o].luminanceCoefficients)},define:function(s){Object.assign(this.spaces,s)},_getMatrix:function(s,o,a){return s.copy(this.spaces[o].toXYZ).multiply(this.spaces[a].fromXYZ)},_getDrawingBufferColorSpace:function(s){return this.spaces[s].outputColorSpaceConfig.drawingBufferColorSpace},_getUnpackColorSpace:function(s=this.workingColorSpace){return this.spaces[s].workingColorSpaceConfig.unpackColorSpace}},t=[.64,.33,.3,.6,.15,.06],e=[.2126,.7152,.0722],n=[.3127,.329];return i.define({[ar]:{primaries:t,whitePoint:n,transfer:Sc,toXYZ:Vu,fromXYZ:Wu,luminanceCoefficients:e,workingColorSpaceConfig:{unpackColorSpace:Ai},outputColorSpaceConfig:{drawingBufferColorSpace:Ai}},[Ai]:{primaries:t,whitePoint:n,transfer:Ee,toXYZ:Vu,fromXYZ:Wu,luminanceCoefficients:e,outputColorSpaceConfig:{drawingBufferColorSpace:Ai}}}),i}const fe=a0();function Ss(i){return i<.04045?i*.0773993808:Math.pow(i*.9478672986+.0521327014,2.4)}function ir(i){return i<.0031308?i*12.92:1.055*Math.pow(i,.41666)-.055}let vo;class c0{static getDataURL(t){if(/^data:/i.test(t.src)||typeof HTMLCanvasElement>"u")return t.src;let e;if(t instanceof HTMLCanvasElement)e=t;else{vo===void 0&&(vo=yc("canvas")),vo.width=t.width,vo.height=t.height;const n=vo.getContext("2d");t instanceof ImageData?n.putImageData(t,0,0):n.drawImage(t,0,0,t.width,t.height),e=vo}return e.width>2048||e.height>2048?(console.warn("THREE.ImageUtils.getDataURL: Image converted to jpg for performance reasons",t),e.toDataURL("image/jpeg",.6)):e.toDataURL("image/png")}static sRGBToLinear(t){if(typeof HTMLImageElement<"u"&&t instanceof HTMLImageElement||typeof HTMLCanvasElement<"u"&&t instanceof HTMLCanvasElement||typeof ImageBitmap<"u"&&t instanceof ImageBitmap){const e=yc("canvas");e.width=t.width,e.height=t.height;const n=e.getContext("2d");n.drawImage(t,0,0,t.width,t.height);const s=n.getImageData(0,0,t.width,t.height),o=s.data;for(let a=0;a<o.length;a++)o[a]=Ss(o[a]/255)*255;return n.putImageData(s,0,0),e}else if(t.data){const e=t.data.slice(0);for(let n=0;n<e.length;n++)e instanceof Uint8Array||e instanceof Uint8ClampedArray?e[n]=Math.floor(Ss(e[n]/255)*255):e[n]=Ss(e[n]);return{data:e,width:t.width,height:t.height}}else return console.warn("THREE.ImageUtils.sRGBToLinear(): Unsupported image type. No color space conversion applied."),t}}let l0=0;class Kh{constructor(t=null){this.isSource=!0,Object.defineProperty(this,"id",{value:l0++}),this.uuid=Ms(),this.data=t,this.dataReady=!0,this.version=0}set needsUpdate(t){t===!0&&this.version++}toJSON(t){const e=t===void 0||typeof t=="string";if(!e&&t.images[this.uuid]!==void 0)return t.images[this.uuid];const n={uuid:this.uuid,url:""},s=this.data;if(s!==null){let o;if(Array.isArray(s)){o=[];for(let a=0,r=s.length;a<r;a++)s[a].isDataTexture?o.push(Vc(s[a].image)):o.push(Vc(s[a]))}else o=Vc(s);n.url=o}return e||(t.images[this.uuid]=n),n}}function Vc(i){return typeof HTMLImageElement<"u"&&i instanceof HTMLImageElement||typeof HTMLCanvasElement<"u"&&i instanceof HTMLCanvasElement||typeof ImageBitmap<"u"&&i instanceof ImageBitmap?c0.getDataURL(i):i.data?{data:Array.from(i.data),width:i.width,height:i.height,type:i.data.constructor.name}:(console.warn("THREE.Texture: Unable to serialize Texture."),{})}let u0=0;class In extends mr{constructor(t=In.DEFAULT_IMAGE,e=In.DEFAULT_MAPPING,n=1001,s=1001,o=1006,a=1008,r=1023,c=1009,l=In.DEFAULT_ANISOTROPY,u=""){super(),this.isTexture=!0,Object.defineProperty(this,"id",{value:u0++}),this.uuid=Ms(),this.name="",this.source=new Kh(t),this.mipmaps=[],this.mapping=e,this.channel=0,this.wrapS=n,this.wrapT=s,this.magFilter=o,this.minFilter=a,this.anisotropy=l,this.format=r,this.internalFormat=null,this.type=c,this.offset=new bt(0,0),this.repeat=new bt(1,1),this.center=new bt(0,0),this.rotation=0,this.matrixAutoUpdate=!0,this.matrix=new ie,this.generateMipmaps=!0,this.premultiplyAlpha=!1,this.flipY=!0,this.unpackAlignment=4,this.colorSpace=u,this.userData={},this.version=0,this.onUpdate=null,this.renderTarget=null,this.isRenderTargetTexture=!1,this.pmremVersion=0}get image(){return this.source.data}set image(t=null){this.source.data=t}updateMatrix(){this.matrix.setUvTransform(this.offset.x,this.offset.y,this.repeat.x,this.repeat.y,this.rotation,this.center.x,this.center.y)}clone(){return new this.constructor().copy(this)}copy(t){return this.name=t.name,this.source=t.source,this.mipmaps=t.mipmaps.slice(0),this.mapping=t.mapping,this.channel=t.channel,this.wrapS=t.wrapS,this.wrapT=t.wrapT,this.magFilter=t.magFilter,this.minFilter=t.minFilter,this.anisotropy=t.anisotropy,this.format=t.format,this.internalFormat=t.internalFormat,this.type=t.type,this.offset.copy(t.offset),this.repeat.copy(t.repeat),this.center.copy(t.center),this.rotation=t.rotation,this.matrixAutoUpdate=t.matrixAutoUpdate,this.matrix.copy(t.matrix),this.generateMipmaps=t.generateMipmaps,this.premultiplyAlpha=t.premultiplyAlpha,this.flipY=t.flipY,this.unpackAlignment=t.unpackAlignment,this.colorSpace=t.colorSpace,this.renderTarget=t.renderTarget,this.isRenderTargetTexture=t.isRenderTargetTexture,this.userData=JSON.parse(JSON.stringify(t.userData)),this.needsUpdate=!0,this}toJSON(t){const e=t===void 0||typeof t=="string";if(!e&&t.textures[this.uuid]!==void 0)return t.textures[this.uuid];const n={metadata:{version:4.6,type:"Texture",generator:"Texture.toJSON"},uuid:this.uuid,name:this.name,image:this.source.toJSON(t).uuid,mapping:this.mapping,channel:this.channel,repeat:[this.repeat.x,this.repeat.y],offset:[this.offset.x,this.offset.y],center:[this.center.x,this.center.y],rotation:this.rotation,wrap:[this.wrapS,this.wrapT],format:this.format,internalFormat:this.internalFormat,type:this.type,colorSpace:this.colorSpace,minFilter:this.minFilter,magFilter:this.magFilter,anisotropy:this.anisotropy,flipY:this.flipY,generateMipmaps:this.generateMipmaps,premultiplyAlpha:this.premultiplyAlpha,unpackAlignment:this.unpackAlignment};return Object.keys(this.userData).length>0&&(n.userData=this.userData),e||(t.textures[this.uuid]=n),n}dispose(){this.dispatchEvent({type:"dispose"})}transformUv(t){if(this.mapping!==300)return t;if(t.applyMatrix3(this.matrix),t.x<0||t.x>1)switch(this.wrapS){case 1e3:t.x=t.x-Math.floor(t.x);break;case 1001:t.x=t.x<0?0:1;break;case 1002:Math.abs(Math.floor(t.x)%2)===1?t.x=Math.ceil(t.x)-t.x:t.x=t.x-Math.floor(t.x);break}if(t.y<0||t.y>1)switch(this.wrapT){case 1e3:t.y=t.y-Math.floor(t.y);break;case 1001:t.y=t.y<0?0:1;break;case 1002:Math.abs(Math.floor(t.y)%2)===1?t.y=Math.ceil(t.y)-t.y:t.y=t.y-Math.floor(t.y);break}return this.flipY&&(t.y=1-t.y),t}set needsUpdate(t){t===!0&&(this.version++,this.source.needsUpdate=!0)}set needsPMREMUpdate(t){t===!0&&this.pmremVersion++}}In.DEFAULT_IMAGE=null;In.DEFAULT_MAPPING=300;In.DEFAULT_ANISOTROPY=1;class be{constructor(t=0,e=0,n=0,s=1){be.prototype.isVector4=!0,this.x=t,this.y=e,this.z=n,this.w=s}get width(){return this.z}set width(t){this.z=t}get height(){return this.w}set height(t){this.w=t}set(t,e,n,s){return this.x=t,this.y=e,this.z=n,this.w=s,this}setScalar(t){return this.x=t,this.y=t,this.z=t,this.w=t,this}setX(t){return this.x=t,this}setY(t){return this.y=t,this}setZ(t){return this.z=t,this}setW(t){return this.w=t,this}setComponent(t,e){switch(t){case 0:this.x=e;break;case 1:this.y=e;break;case 2:this.z=e;break;case 3:this.w=e;break;default:throw new Error("index is out of range: "+t)}return this}getComponent(t){switch(t){case 0:return this.x;case 1:return this.y;case 2:return this.z;case 3:return this.w;default:throw new Error("index is out of range: "+t)}}clone(){return new this.constructor(this.x,this.y,this.z,this.w)}copy(t){return this.x=t.x,this.y=t.y,this.z=t.z,this.w=t.w!==void 0?t.w:1,this}add(t){return this.x+=t.x,this.y+=t.y,this.z+=t.z,this.w+=t.w,this}addScalar(t){return this.x+=t,this.y+=t,this.z+=t,this.w+=t,this}addVectors(t,e){return this.x=t.x+e.x,this.y=t.y+e.y,this.z=t.z+e.z,this.w=t.w+e.w,this}addScaledVector(t,e){return this.x+=t.x*e,this.y+=t.y*e,this.z+=t.z*e,this.w+=t.w*e,this}sub(t){return this.x-=t.x,this.y-=t.y,this.z-=t.z,this.w-=t.w,this}subScalar(t){return this.x-=t,this.y-=t,this.z-=t,this.w-=t,this}subVectors(t,e){return this.x=t.x-e.x,this.y=t.y-e.y,this.z=t.z-e.z,this.w=t.w-e.w,this}multiply(t){return this.x*=t.x,this.y*=t.y,this.z*=t.z,this.w*=t.w,this}multiplyScalar(t){return this.x*=t,this.y*=t,this.z*=t,this.w*=t,this}applyMatrix4(t){const e=this.x,n=this.y,s=this.z,o=this.w,a=t.elements;return this.x=a[0]*e+a[4]*n+a[8]*s+a[12]*o,this.y=a[1]*e+a[5]*n+a[9]*s+a[13]*o,this.z=a[2]*e+a[6]*n+a[10]*s+a[14]*o,this.w=a[3]*e+a[7]*n+a[11]*s+a[15]*o,this}divide(t){return this.x/=t.x,this.y/=t.y,this.z/=t.z,this.w/=t.w,this}divideScalar(t){return this.multiplyScalar(1/t)}setAxisAngleFromQuaternion(t){this.w=2*Math.acos(t.w);const e=Math.sqrt(1-t.w*t.w);return e<1e-4?(this.x=1,this.y=0,this.z=0):(this.x=t.x/e,this.y=t.y/e,this.z=t.z/e),this}setAxisAngleFromRotationMatrix(t){let e,n,s,o;const c=t.elements,l=c[0],u=c[4],d=c[8],f=c[1],h=c[5],p=c[9],_=c[2],m=c[6],g=c[10];if(Math.abs(u-f)<.01&&Math.abs(d-_)<.01&&Math.abs(p-m)<.01){if(Math.abs(u+f)<.1&&Math.abs(d+_)<.1&&Math.abs(p+m)<.1&&Math.abs(l+h+g-3)<.1)return this.set(1,0,0,0),this;e=Math.PI;const x=(l+1)/2,M=(h+1)/2,I=(g+1)/2,P=(u+f)/4,U=(d+_)/4,w=(p+m)/4;return x>M&&x>I?x<.01?(n=0,s=.707106781,o=.707106781):(n=Math.sqrt(x),s=P/n,o=U/n):M>I?M<.01?(n=.707106781,s=0,o=.707106781):(s=Math.sqrt(M),n=P/s,o=w/s):I<.01?(n=.707106781,s=.707106781,o=0):(o=Math.sqrt(I),n=U/o,s=w/o),this.set(n,s,o,e),this}let S=Math.sqrt((m-p)*(m-p)+(d-_)*(d-_)+(f-u)*(f-u));return Math.abs(S)<.001&&(S=1),this.x=(m-p)/S,this.y=(d-_)/S,this.z=(f-u)/S,this.w=Math.acos((l+h+g-1)/2),this}setFromMatrixPosition(t){const e=t.elements;return this.x=e[12],this.y=e[13],this.z=e[14],this.w=e[15],this}min(t){return this.x=Math.min(this.x,t.x),this.y=Math.min(this.y,t.y),this.z=Math.min(this.z,t.z),this.w=Math.min(this.w,t.w),this}max(t){return this.x=Math.max(this.x,t.x),this.y=Math.max(this.y,t.y),this.z=Math.max(this.z,t.z),this.w=Math.max(this.w,t.w),this}clamp(t,e){return this.x=ae(this.x,t.x,e.x),this.y=ae(this.y,t.y,e.y),this.z=ae(this.z,t.z,e.z),this.w=ae(this.w,t.w,e.w),this}clampScalar(t,e){return this.x=ae(this.x,t,e),this.y=ae(this.y,t,e),this.z=ae(this.z,t,e),this.w=ae(this.w,t,e),this}clampLength(t,e){const n=this.length();return this.divideScalar(n||1).multiplyScalar(ae(n,t,e))}floor(){return this.x=Math.floor(this.x),this.y=Math.floor(this.y),this.z=Math.floor(this.z),this.w=Math.floor(this.w),this}ceil(){return this.x=Math.ceil(this.x),this.y=Math.ceil(this.y),this.z=Math.ceil(this.z),this.w=Math.ceil(this.w),this}round(){return this.x=Math.round(this.x),this.y=Math.round(this.y),this.z=Math.round(this.z),this.w=Math.round(this.w),this}roundToZero(){return this.x=Math.trunc(this.x),this.y=Math.trunc(this.y),this.z=Math.trunc(this.z),this.w=Math.trunc(this.w),this}negate(){return this.x=-this.x,this.y=-this.y,this.z=-this.z,this.w=-this.w,this}dot(t){return this.x*t.x+this.y*t.y+this.z*t.z+this.w*t.w}lengthSq(){return this.x*this.x+this.y*this.y+this.z*this.z+this.w*this.w}length(){return Math.sqrt(this.x*this.x+this.y*this.y+this.z*this.z+this.w*this.w)}manhattanLength(){return Math.abs(this.x)+Math.abs(this.y)+Math.abs(this.z)+Math.abs(this.w)}normalize(){return this.divideScalar(this.length()||1)}setLength(t){return this.normalize().multiplyScalar(t)}lerp(t,e){return this.x+=(t.x-this.x)*e,this.y+=(t.y-this.y)*e,this.z+=(t.z-this.z)*e,this.w+=(t.w-this.w)*e,this}lerpVectors(t,e,n){return this.x=t.x+(e.x-t.x)*n,this.y=t.y+(e.y-t.y)*n,this.z=t.z+(e.z-t.z)*n,this.w=t.w+(e.w-t.w)*n,this}equals(t){return t.x===this.x&&t.y===this.y&&t.z===this.z&&t.w===this.w}fromArray(t,e=0){return this.x=t[e],this.y=t[e+1],this.z=t[e+2],this.w=t[e+3],this}toArray(t=[],e=0){return t[e]=this.x,t[e+1]=this.y,t[e+2]=this.z,t[e+3]=this.w,t}fromBufferAttribute(t,e){return this.x=t.getX(e),this.y=t.getY(e),this.z=t.getZ(e),this.w=t.getW(e),this}random(){return this.x=Math.random(),this.y=Math.random(),this.z=Math.random(),this.w=Math.random(),this}*[Symbol.iterator](){yield this.x,yield this.y,yield this.z,yield this.w}}class d0 extends mr{constructor(t=1,e=1,n={}){super(),this.isRenderTarget=!0,this.width=t,this.height=e,this.depth=1,this.scissor=new be(0,0,t,e),this.scissorTest=!1,this.viewport=new be(0,0,t,e);const s={width:t,height:e,depth:1};n=Object.assign({generateMipmaps:!1,internalFormat:null,minFilter:1006,depthBuffer:!0,stencilBuffer:!1,resolveDepthBuffer:!0,resolveStencilBuffer:!0,depthTexture:null,samples:0,count:1},n);const o=new In(s,n.mapping,n.wrapS,n.wrapT,n.magFilter,n.minFilter,n.format,n.type,n.anisotropy,n.colorSpace);o.flipY=!1,o.generateMipmaps=n.generateMipmaps,o.internalFormat=n.internalFormat,this.textures=[];const a=n.count;for(let r=0;r<a;r++)this.textures[r]=o.clone(),this.textures[r].isRenderTargetTexture=!0,this.textures[r].renderTarget=this;this.depthBuffer=n.depthBuffer,this.stencilBuffer=n.stencilBuffer,this.resolveDepthBuffer=n.resolveDepthBuffer,this.resolveStencilBuffer=n.resolveStencilBuffer,this._depthTexture=null,this.depthTexture=n.depthTexture,this.samples=n.samples}get texture(){return this.textures[0]}set texture(t){this.textures[0]=t}set depthTexture(t){this._depthTexture!==null&&(this._depthTexture.renderTarget=null),t!==null&&(t.renderTarget=this),this._depthTexture=t}get depthTexture(){return this._depthTexture}setSize(t,e,n=1){if(this.width!==t||this.height!==e||this.depth!==n){this.width=t,this.height=e,this.depth=n;for(let s=0,o=this.textures.length;s<o;s++)this.textures[s].image.width=t,this.textures[s].image.height=e,this.textures[s].image.depth=n;this.dispose()}this.viewport.set(0,0,t,e),this.scissor.set(0,0,t,e)}clone(){return new this.constructor().copy(this)}copy(t){this.width=t.width,this.height=t.height,this.depth=t.depth,this.scissor.copy(t.scissor),this.scissorTest=t.scissorTest,this.viewport.copy(t.viewport),this.textures.length=0;for(let n=0,s=t.textures.length;n<s;n++)this.textures[n]=t.textures[n].clone(),this.textures[n].isRenderTargetTexture=!0,this.textures[n].renderTarget=this;const e=Object.assign({},t.texture.image);return this.texture.source=new Kh(e),this.depthBuffer=t.depthBuffer,this.stencilBuffer=t.stencilBuffer,this.resolveDepthBuffer=t.resolveDepthBuffer,this.resolveStencilBuffer=t.resolveStencilBuffer,t.depthTexture!==null&&(this.depthTexture=t.depthTexture.clone()),this.samples=t.samples,this}dispose(){this.dispatchEvent({type:"dispose"})}}class li extends d0{constructor(t=1,e=1,n={}){super(t,e,n),this.isWebGLRenderTarget=!0}}class Xh extends In{constructor(t=null,e=1,n=1,s=1){super(null),this.isDataArrayTexture=!0,this.image={data:t,width:e,height:n,depth:s},this.magFilter=1003,this.minFilter=1003,this.wrapR=1001,this.generateMipmaps=!1,this.flipY=!1,this.unpackAlignment=1,this.layerUpdates=new Set}addLayerUpdate(t){this.layerUpdates.add(t)}clearLayerUpdates(){this.layerUpdates.clear()}}class h0 extends In{constructor(t=null,e=1,n=1,s=1){super(null),this.isData3DTexture=!0,this.image={data:t,width:e,height:n,depth:s},this.magFilter=1003,this.minFilter=1003,this.wrapR=1001,this.generateMipmaps=!1,this.flipY=!1,this.unpackAlignment=1}}class Re{constructor(t=0,e=0,n=0,s=1){this.isQuaternion=!0,this._x=t,this._y=e,this._z=n,this._w=s}static slerpFlat(t,e,n,s,o,a,r){let c=n[s+0],l=n[s+1],u=n[s+2],d=n[s+3];const f=o[a+0],h=o[a+1],p=o[a+2],_=o[a+3];if(r===0){t[e+0]=c,t[e+1]=l,t[e+2]=u,t[e+3]=d;return}if(r===1){t[e+0]=f,t[e+1]=h,t[e+2]=p,t[e+3]=_;return}if(d!==_||c!==f||l!==h||u!==p){let m=1-r;const g=c*f+l*h+u*p+d*_,S=g>=0?1:-1,x=1-g*g;if(x>Number.EPSILON){const I=Math.sqrt(x),P=Math.atan2(I,g*S);m=Math.sin(m*P)/I,r=Math.sin(r*P)/I}const M=r*S;if(c=c*m+f*M,l=l*m+h*M,u=u*m+p*M,d=d*m+_*M,m===1-r){const I=1/Math.sqrt(c*c+l*l+u*u+d*d);c*=I,l*=I,u*=I,d*=I}}t[e]=c,t[e+1]=l,t[e+2]=u,t[e+3]=d}static multiplyQuaternionsFlat(t,e,n,s,o,a){const r=n[s],c=n[s+1],l=n[s+2],u=n[s+3],d=o[a],f=o[a+1],h=o[a+2],p=o[a+3];return t[e]=r*p+u*d+c*h-l*f,t[e+1]=c*p+u*f+l*d-r*h,t[e+2]=l*p+u*h+r*f-c*d,t[e+3]=u*p-r*d-c*f-l*h,t}get x(){return this._x}set x(t){this._x=t,this._onChangeCallback()}get y(){return this._y}set y(t){this._y=t,this._onChangeCallback()}get z(){return this._z}set z(t){this._z=t,this._onChangeCallback()}get w(){return this._w}set w(t){this._w=t,this._onChangeCallback()}set(t,e,n,s){return this._x=t,this._y=e,this._z=n,this._w=s,this._onChangeCallback(),this}clone(){return new this.constructor(this._x,this._y,this._z,this._w)}copy(t){return this._x=t.x,this._y=t.y,this._z=t.z,this._w=t.w,this._onChangeCallback(),this}setFromEuler(t,e=!0){const n=t._x,s=t._y,o=t._z,a=t._order,r=Math.cos,c=Math.sin,l=r(n/2),u=r(s/2),d=r(o/2),f=c(n/2),h=c(s/2),p=c(o/2);switch(a){case"XYZ":this._x=f*u*d+l*h*p,this._y=l*h*d-f*u*p,this._z=l*u*p+f*h*d,this._w=l*u*d-f*h*p;break;case"YXZ":this._x=f*u*d+l*h*p,this._y=l*h*d-f*u*p,this._z=l*u*p-f*h*d,this._w=l*u*d+f*h*p;break;case"ZXY":this._x=f*u*d-l*h*p,this._y=l*h*d+f*u*p,this._z=l*u*p+f*h*d,this._w=l*u*d-f*h*p;break;case"ZYX":this._x=f*u*d-l*h*p,this._y=l*h*d+f*u*p,this._z=l*u*p-f*h*d,this._w=l*u*d+f*h*p;break;case"YZX":this._x=f*u*d+l*h*p,this._y=l*h*d+f*u*p,this._z=l*u*p-f*h*d,this._w=l*u*d-f*h*p;break;case"XZY":this._x=f*u*d-l*h*p,this._y=l*h*d-f*u*p,this._z=l*u*p+f*h*d,this._w=l*u*d+f*h*p;break;default:console.warn("THREE.Quaternion: .setFromEuler() encountered an unknown order: "+a)}return e===!0&&this._onChangeCallback(),this}setFromAxisAngle(t,e){const n=e/2,s=Math.sin(n);return this._x=t.x*s,this._y=t.y*s,this._z=t.z*s,this._w=Math.cos(n),this._onChangeCallback(),this}setFromRotationMatrix(t){const e=t.elements,n=e[0],s=e[4],o=e[8],a=e[1],r=e[5],c=e[9],l=e[2],u=e[6],d=e[10],f=n+r+d;if(f>0){const h=.5/Math.sqrt(f+1);this._w=.25/h,this._x=(u-c)*h,this._y=(o-l)*h,this._z=(a-s)*h}else if(n>r&&n>d){const h=2*Math.sqrt(1+n-r-d);this._w=(u-c)/h,this._x=.25*h,this._y=(s+a)/h,this._z=(o+l)/h}else if(r>d){const h=2*Math.sqrt(1+r-n-d);this._w=(o-l)/h,this._x=(s+a)/h,this._y=.25*h,this._z=(c+u)/h}else{const h=2*Math.sqrt(1+d-n-r);this._w=(a-s)/h,this._x=(o+l)/h,this._y=(c+u)/h,this._z=.25*h}return this._onChangeCallback(),this}setFromUnitVectors(t,e){let n=t.dot(e)+1;return n<Number.EPSILON?(n=0,Math.abs(t.x)>Math.abs(t.z)?(this._x=-t.y,this._y=t.x,this._z=0,this._w=n):(this._x=0,this._y=-t.z,this._z=t.y,this._w=n)):(this._x=t.y*e.z-t.z*e.y,this._y=t.z*e.x-t.x*e.z,this._z=t.x*e.y-t.y*e.x,this._w=n),this.normalize()}angleTo(t){return 2*Math.acos(Math.abs(ae(this.dot(t),-1,1)))}rotateTowards(t,e){const n=this.angleTo(t);if(n===0)return this;const s=Math.min(1,e/n);return this.slerp(t,s),this}identity(){return this.set(0,0,0,1)}invert(){return this.conjugate()}conjugate(){return this._x*=-1,this._y*=-1,this._z*=-1,this._onChangeCallback(),this}dot(t){return this._x*t._x+this._y*t._y+this._z*t._z+this._w*t._w}lengthSq(){return this._x*this._x+this._y*this._y+this._z*this._z+this._w*this._w}length(){return Math.sqrt(this._x*this._x+this._y*this._y+this._z*this._z+this._w*this._w)}normalize(){let t=this.length();return t===0?(this._x=0,this._y=0,this._z=0,this._w=1):(t=1/t,this._x=this._x*t,this._y=this._y*t,this._z=this._z*t,this._w=this._w*t),this._onChangeCallback(),this}multiply(t){return this.multiplyQuaternions(this,t)}premultiply(t){return this.multiplyQuaternions(t,this)}multiplyQuaternions(t,e){const n=t._x,s=t._y,o=t._z,a=t._w,r=e._x,c=e._y,l=e._z,u=e._w;return this._x=n*u+a*r+s*l-o*c,this._y=s*u+a*c+o*r-n*l,this._z=o*u+a*l+n*c-s*r,this._w=a*u-n*r-s*c-o*l,this._onChangeCallback(),this}slerp(t,e){if(e===0)return this;if(e===1)return this.copy(t);const n=this._x,s=this._y,o=this._z,a=this._w;let r=a*t._w+n*t._x+s*t._y+o*t._z;if(r<0?(this._w=-t._w,this._x=-t._x,this._y=-t._y,this._z=-t._z,r=-r):this.copy(t),r>=1)return this._w=a,this._x=n,this._y=s,this._z=o,this;const c=1-r*r;if(c<=Number.EPSILON){const h=1-e;return this._w=h*a+e*this._w,this._x=h*n+e*this._x,this._y=h*s+e*this._y,this._z=h*o+e*this._z,this.normalize(),this}const l=Math.sqrt(c),u=Math.atan2(l,r),d=Math.sin((1-e)*u)/l,f=Math.sin(e*u)/l;return this._w=a*d+this._w*f,this._x=n*d+this._x*f,this._y=s*d+this._y*f,this._z=o*d+this._z*f,this._onChangeCallback(),this}slerpQuaternions(t,e,n){return this.copy(t).slerp(e,n)}random(){const t=2*Math.PI*Math.random(),e=2*Math.PI*Math.random(),n=Math.random(),s=Math.sqrt(1-n),o=Math.sqrt(n);return this.set(s*Math.sin(t),s*Math.cos(t),o*Math.sin(e),o*Math.cos(e))}equals(t){return t._x===this._x&&t._y===this._y&&t._z===this._z&&t._w===this._w}fromArray(t,e=0){return this._x=t[e],this._y=t[e+1],this._z=t[e+2],this._w=t[e+3],this._onChangeCallback(),this}toArray(t=[],e=0){return t[e]=this._x,t[e+1]=this._y,t[e+2]=this._z,t[e+3]=this._w,t}fromBufferAttribute(t,e){return this._x=t.getX(e),this._y=t.getY(e),this._z=t.getZ(e),this._w=t.getW(e),this._onChangeCallback(),this}toJSON(){return this.toArray()}_onChange(t){return this._onChangeCallback=t,this}_onChangeCallback(){}*[Symbol.iterator](){yield this._x,yield this._y,yield this._z,yield this._w}}class D{constructor(t=0,e=0,n=0){D.prototype.isVector3=!0,this.x=t,this.y=e,this.z=n}set(t,e,n){return n===void 0&&(n=this.z),this.x=t,this.y=e,this.z=n,this}setScalar(t){return this.x=t,this.y=t,this.z=t,this}setX(t){return this.x=t,this}setY(t){return this.y=t,this}setZ(t){return this.z=t,this}setComponent(t,e){switch(t){case 0:this.x=e;break;case 1:this.y=e;break;case 2:this.z=e;break;default:throw new Error("index is out of range: "+t)}return this}getComponent(t){switch(t){case 0:return this.x;case 1:return this.y;case 2:return this.z;default:throw new Error("index is out of range: "+t)}}clone(){return new this.constructor(this.x,this.y,this.z)}copy(t){return this.x=t.x,this.y=t.y,this.z=t.z,this}add(t){return this.x+=t.x,this.y+=t.y,this.z+=t.z,this}addScalar(t){return this.x+=t,this.y+=t,this.z+=t,this}addVectors(t,e){return this.x=t.x+e.x,this.y=t.y+e.y,this.z=t.z+e.z,this}addScaledVector(t,e){return this.x+=t.x*e,this.y+=t.y*e,this.z+=t.z*e,this}sub(t){return this.x-=t.x,this.y-=t.y,this.z-=t.z,this}subScalar(t){return this.x-=t,this.y-=t,this.z-=t,this}subVectors(t,e){return this.x=t.x-e.x,this.y=t.y-e.y,this.z=t.z-e.z,this}multiply(t){return this.x*=t.x,this.y*=t.y,this.z*=t.z,this}multiplyScalar(t){return this.x*=t,this.y*=t,this.z*=t,this}multiplyVectors(t,e){return this.x=t.x*e.x,this.y=t.y*e.y,this.z=t.z*e.z,this}applyEuler(t){return this.applyQuaternion(Yu.setFromEuler(t))}applyAxisAngle(t,e){return this.applyQuaternion(Yu.setFromAxisAngle(t,e))}applyMatrix3(t){const e=this.x,n=this.y,s=this.z,o=t.elements;return this.x=o[0]*e+o[3]*n+o[6]*s,this.y=o[1]*e+o[4]*n+o[7]*s,this.z=o[2]*e+o[5]*n+o[8]*s,this}applyNormalMatrix(t){return this.applyMatrix3(t).normalize()}applyMatrix4(t){const e=this.x,n=this.y,s=this.z,o=t.elements,a=1/(o[3]*e+o[7]*n+o[11]*s+o[15]);return this.x=(o[0]*e+o[4]*n+o[8]*s+o[12])*a,this.y=(o[1]*e+o[5]*n+o[9]*s+o[13])*a,this.z=(o[2]*e+o[6]*n+o[10]*s+o[14])*a,this}applyQuaternion(t){const e=this.x,n=this.y,s=this.z,o=t.x,a=t.y,r=t.z,c=t.w,l=2*(a*s-r*n),u=2*(r*e-o*s),d=2*(o*n-a*e);return this.x=e+c*l+a*d-r*u,this.y=n+c*u+r*l-o*d,this.z=s+c*d+o*u-a*l,this}project(t){return this.applyMatrix4(t.matrixWorldInverse).applyMatrix4(t.projectionMatrix)}unproject(t){return this.applyMatrix4(t.projectionMatrixInverse).applyMatrix4(t.matrixWorld)}transformDirection(t){const e=this.x,n=this.y,s=this.z,o=t.elements;return this.x=o[0]*e+o[4]*n+o[8]*s,this.y=o[1]*e+o[5]*n+o[9]*s,this.z=o[2]*e+o[6]*n+o[10]*s,this.normalize()}divide(t){return this.x/=t.x,this.y/=t.y,this.z/=t.z,this}divideScalar(t){return this.multiplyScalar(1/t)}min(t){return this.x=Math.min(this.x,t.x),this.y=Math.min(this.y,t.y),this.z=Math.min(this.z,t.z),this}max(t){return this.x=Math.max(this.x,t.x),this.y=Math.max(this.y,t.y),this.z=Math.max(this.z,t.z),this}clamp(t,e){return this.x=ae(this.x,t.x,e.x),this.y=ae(this.y,t.y,e.y),this.z=ae(this.z,t.z,e.z),this}clampScalar(t,e){return this.x=ae(this.x,t,e),this.y=ae(this.y,t,e),this.z=ae(this.z,t,e),this}clampLength(t,e){const n=this.length();return this.divideScalar(n||1).multiplyScalar(ae(n,t,e))}floor(){return this.x=Math.floor(this.x),this.y=Math.floor(this.y),this.z=Math.floor(this.z),this}ceil(){return this.x=Math.ceil(this.x),this.y=Math.ceil(this.y),this.z=Math.ceil(this.z),this}round(){return this.x=Math.round(this.x),this.y=Math.round(this.y),this.z=Math.round(this.z),this}roundToZero(){return this.x=Math.trunc(this.x),this.y=Math.trunc(this.y),this.z=Math.trunc(this.z),this}negate(){return this.x=-this.x,this.y=-this.y,this.z=-this.z,this}dot(t){return this.x*t.x+this.y*t.y+this.z*t.z}lengthSq(){return this.x*this.x+this.y*this.y+this.z*this.z}length(){return Math.sqrt(this.x*this.x+this.y*this.y+this.z*this.z)}manhattanLength(){return Math.abs(this.x)+Math.abs(this.y)+Math.abs(this.z)}normalize(){return this.divideScalar(this.length()||1)}setLength(t){return this.normalize().multiplyScalar(t)}lerp(t,e){return this.x+=(t.x-this.x)*e,this.y+=(t.y-this.y)*e,this.z+=(t.z-this.z)*e,this}lerpVectors(t,e,n){return this.x=t.x+(e.x-t.x)*n,this.y=t.y+(e.y-t.y)*n,this.z=t.z+(e.z-t.z)*n,this}cross(t){return this.crossVectors(this,t)}crossVectors(t,e){const n=t.x,s=t.y,o=t.z,a=e.x,r=e.y,c=e.z;return this.x=s*c-o*r,this.y=o*a-n*c,this.z=n*r-s*a,this}projectOnVector(t){const e=t.lengthSq();if(e===0)return this.set(0,0,0);const n=t.dot(this)/e;return this.copy(t).multiplyScalar(n)}projectOnPlane(t){return Wc.copy(this).projectOnVector(t),this.sub(Wc)}reflect(t){return this.sub(Wc.copy(t).multiplyScalar(2*this.dot(t)))}angleTo(t){const e=Math.sqrt(this.lengthSq()*t.lengthSq());if(e===0)return Math.PI/2;const n=this.dot(t)/e;return Math.acos(ae(n,-1,1))}distanceTo(t){return Math.sqrt(this.distanceToSquared(t))}distanceToSquared(t){const e=this.x-t.x,n=this.y-t.y,s=this.z-t.z;return e*e+n*n+s*s}manhattanDistanceTo(t){return Math.abs(this.x-t.x)+Math.abs(this.y-t.y)+Math.abs(this.z-t.z)}setFromSpherical(t){return this.setFromSphericalCoords(t.radius,t.phi,t.theta)}setFromSphericalCoords(t,e,n){const s=Math.sin(e)*t;return this.x=s*Math.sin(n),this.y=Math.cos(e)*t,this.z=s*Math.cos(n),this}setFromCylindrical(t){return this.setFromCylindricalCoords(t.radius,t.theta,t.y)}setFromCylindricalCoords(t,e,n){return this.x=t*Math.sin(e),this.y=n,this.z=t*Math.cos(e),this}setFromMatrixPosition(t){const e=t.elements;return this.x=e[12],this.y=e[13],this.z=e[14],this}setFromMatrixScale(t){const e=this.setFromMatrixColumn(t,0).length(),n=this.setFromMatrixColumn(t,1).length(),s=this.setFromMatrixColumn(t,2).length();return this.x=e,this.y=n,this.z=s,this}setFromMatrixColumn(t,e){return this.fromArray(t.elements,e*4)}setFromMatrix3Column(t,e){return this.fromArray(t.elements,e*3)}setFromEuler(t){return this.x=t._x,this.y=t._y,this.z=t._z,this}setFromColor(t){return this.x=t.r,this.y=t.g,this.z=t.b,this}equals(t){return t.x===this.x&&t.y===this.y&&t.z===this.z}fromArray(t,e=0){return this.x=t[e],this.y=t[e+1],this.z=t[e+2],this}toArray(t=[],e=0){return t[e]=this.x,t[e+1]=this.y,t[e+2]=this.z,t}fromBufferAttribute(t,e){return this.x=t.getX(e),this.y=t.getY(e),this.z=t.getZ(e),this}random(){return this.x=Math.random(),this.y=Math.random(),this.z=Math.random(),this}randomDirection(){const t=Math.random()*Math.PI*2,e=Math.random()*2-1,n=Math.sqrt(1-e*e);return this.x=n*Math.cos(t),this.y=e,this.z=n*Math.sin(t),this}*[Symbol.iterator](){yield this.x,yield this.y,yield this.z}}const Wc=new D,Yu=new Re;class cn{constructor(t=new D(1/0,1/0,1/0),e=new D(-1/0,-1/0,-1/0)){this.isBox3=!0,this.min=t,this.max=e}set(t,e){return this.min.copy(t),this.max.copy(e),this}setFromArray(t){this.makeEmpty();for(let e=0,n=t.length;e<n;e+=3)this.expandByPoint(Pi.fromArray(t,e));return this}setFromBufferAttribute(t){this.makeEmpty();for(let e=0,n=t.count;e<n;e++)this.expandByPoint(Pi.fromBufferAttribute(t,e));return this}setFromPoints(t){this.makeEmpty();for(let e=0,n=t.length;e<n;e++)this.expandByPoint(t[e]);return this}setFromCenterAndSize(t,e){const n=Pi.copy(e).multiplyScalar(.5);return this.min.copy(t).sub(n),this.max.copy(t).add(n),this}setFromObject(t,e=!1){return this.makeEmpty(),this.expandByObject(t,e)}clone(){return new this.constructor().copy(this)}copy(t){return this.min.copy(t.min),this.max.copy(t.max),this}makeEmpty(){return this.min.x=this.min.y=this.min.z=1/0,this.max.x=this.max.y=this.max.z=-1/0,this}isEmpty(){return this.max.x<this.min.x||this.max.y<this.min.y||this.max.z<this.min.z}getCenter(t){return this.isEmpty()?t.set(0,0,0):t.addVectors(this.min,this.max).multiplyScalar(.5)}getSize(t){return this.isEmpty()?t.set(0,0,0):t.subVectors(this.max,this.min)}expandByPoint(t){return this.min.min(t),this.max.max(t),this}expandByVector(t){return this.min.sub(t),this.max.add(t),this}expandByScalar(t){return this.min.addScalar(-t),this.max.addScalar(t),this}expandByObject(t,e=!1){t.updateWorldMatrix(!1,!1);const n=t.geometry;if(n!==void 0){const o=n.getAttribute("position");if(e===!0&&o!==void 0&&t.isInstancedMesh!==!0)for(let a=0,r=o.count;a<r;a++)t.isMesh===!0?t.getVertexPosition(a,Pi):Pi.fromBufferAttribute(o,a),Pi.applyMatrix4(t.matrixWorld),this.expandByPoint(Pi);else t.boundingBox!==void 0?(t.boundingBox===null&&t.computeBoundingBox(),fa.copy(t.boundingBox)):(n.boundingBox===null&&n.computeBoundingBox(),fa.copy(n.boundingBox)),fa.applyMatrix4(t.matrixWorld),this.union(fa)}const s=t.children;for(let o=0,a=s.length;o<a;o++)this.expandByObject(s[o],e);return this}containsPoint(t){return t.x>=this.min.x&&t.x<=this.max.x&&t.y>=this.min.y&&t.y<=this.max.y&&t.z>=this.min.z&&t.z<=this.max.z}containsBox(t){return this.min.x<=t.min.x&&t.max.x<=this.max.x&&this.min.y<=t.min.y&&t.max.y<=this.max.y&&this.min.z<=t.min.z&&t.max.z<=this.max.z}getParameter(t,e){return e.set((t.x-this.min.x)/(this.max.x-this.min.x),(t.y-this.min.y)/(this.max.y-this.min.y),(t.z-this.min.z)/(this.max.z-this.min.z))}intersectsBox(t){return t.max.x>=this.min.x&&t.min.x<=this.max.x&&t.max.y>=this.min.y&&t.min.y<=this.max.y&&t.max.z>=this.min.z&&t.min.z<=this.max.z}intersectsSphere(t){return this.clampPoint(t.center,Pi),Pi.distanceToSquared(t.center)<=t.radius*t.radius}intersectsPlane(t){let e,n;return t.normal.x>0?(e=t.normal.x*this.min.x,n=t.normal.x*this.max.x):(e=t.normal.x*this.max.x,n=t.normal.x*this.min.x),t.normal.y>0?(e+=t.normal.y*this.min.y,n+=t.normal.y*this.max.y):(e+=t.normal.y*this.max.y,n+=t.normal.y*this.min.y),t.normal.z>0?(e+=t.normal.z*this.min.z,n+=t.normal.z*this.max.z):(e+=t.normal.z*this.max.z,n+=t.normal.z*this.min.z),e<=-t.constant&&n>=-t.constant}intersectsTriangle(t){if(this.isEmpty())return!1;this.getCenter(xr),pa.subVectors(this.max,xr),xo.subVectors(t.a,xr),Mo.subVectors(t.b,xr),So.subVectors(t.c,xr),Es.subVectors(Mo,xo),As.subVectors(So,Mo),Xs.subVectors(xo,So);let e=[0,-Es.z,Es.y,0,-As.z,As.y,0,-Xs.z,Xs.y,Es.z,0,-Es.x,As.z,0,-As.x,Xs.z,0,-Xs.x,-Es.y,Es.x,0,-As.y,As.x,0,-Xs.y,Xs.x,0];return!Yc(e,xo,Mo,So,pa)||(e=[1,0,0,0,1,0,0,0,1],!Yc(e,xo,Mo,So,pa))?!1:(ma.crossVectors(Es,As),e=[ma.x,ma.y,ma.z],Yc(e,xo,Mo,So,pa))}clampPoint(t,e){return e.copy(t).clamp(this.min,this.max)}distanceToPoint(t){return this.clampPoint(t,Pi).distanceTo(t)}getBoundingSphere(t){return this.isEmpty()?t.makeEmpty():(this.getCenter(t.center),t.radius=this.getSize(Pi).length()*.5),t}intersect(t){return this.min.max(t.min),this.max.min(t.max),this.isEmpty()&&this.makeEmpty(),this}union(t){return this.min.min(t.min),this.max.max(t.max),this}applyMatrix4(t){return this.isEmpty()?this:(os[0].set(this.min.x,this.min.y,this.min.z).applyMatrix4(t),os[1].set(this.min.x,this.min.y,this.max.z).applyMatrix4(t),os[2].set(this.min.x,this.max.y,this.min.z).applyMatrix4(t),os[3].set(this.min.x,this.max.y,this.max.z).applyMatrix4(t),os[4].set(this.max.x,this.min.y,this.min.z).applyMatrix4(t),os[5].set(this.max.x,this.min.y,this.max.z).applyMatrix4(t),os[6].set(this.max.x,this.max.y,this.min.z).applyMatrix4(t),os[7].set(this.max.x,this.max.y,this.max.z).applyMatrix4(t),this.setFromPoints(os),this)}translate(t){return this.min.add(t),this.max.add(t),this}equals(t){return t.min.equals(this.min)&&t.max.equals(this.max)}}const os=[new D,new D,new D,new D,new D,new D,new D,new D],Pi=new D,fa=new cn,xo=new D,Mo=new D,So=new D,Es=new D,As=new D,Xs=new D,xr=new D,pa=new D,ma=new D,qs=new D;function Yc(i,t,e,n,s){for(let o=0,a=i.length-3;o<=a;o+=3){qs.fromArray(i,o);const r=s.x*Math.abs(qs.x)+s.y*Math.abs(qs.y)+s.z*Math.abs(qs.z),c=t.dot(qs),l=e.dot(qs),u=n.dot(qs);if(Math.max(-Math.max(c,l,u),Math.min(c,l,u))>r)return!1}return!0}const f0=new cn,Mr=new D,Kc=new D;class Ci{constructor(t=new D,e=-1){this.isSphere=!0,this.center=t,this.radius=e}set(t,e){return this.center.copy(t),this.radius=e,this}setFromPoints(t,e){const n=this.center;e!==void 0?n.copy(e):f0.setFromPoints(t).getCenter(n);let s=0;for(let o=0,a=t.length;o<a;o++)s=Math.max(s,n.distanceToSquared(t[o]));return this.radius=Math.sqrt(s),this}copy(t){return this.center.copy(t.center),this.radius=t.radius,this}isEmpty(){return this.radius<0}makeEmpty(){return this.center.set(0,0,0),this.radius=-1,this}containsPoint(t){return t.distanceToSquared(this.center)<=this.radius*this.radius}distanceToPoint(t){return t.distanceTo(this.center)-this.radius}intersectsSphere(t){const e=this.radius+t.radius;return t.center.distanceToSquared(this.center)<=e*e}intersectsBox(t){return t.intersectsSphere(this)}intersectsPlane(t){return Math.abs(t.distanceToPoint(this.center))<=this.radius}clampPoint(t,e){const n=this.center.distanceToSquared(t);return e.copy(t),n>this.radius*this.radius&&(e.sub(this.center).normalize(),e.multiplyScalar(this.radius).add(this.center)),e}getBoundingBox(t){return this.isEmpty()?(t.makeEmpty(),t):(t.set(this.center,this.center),t.expandByScalar(this.radius),t)}applyMatrix4(t){return this.center.applyMatrix4(t),this.radius=this.radius*t.getMaxScaleOnAxis(),this}translate(t){return this.center.add(t),this}expandByPoint(t){if(this.isEmpty())return this.center.copy(t),this.radius=0,this;Mr.subVectors(t,this.center);const e=Mr.lengthSq();if(e>this.radius*this.radius){const n=Math.sqrt(e),s=(n-this.radius)*.5;this.center.addScaledVector(Mr,s/n),this.radius+=s}return this}union(t){return t.isEmpty()?this:this.isEmpty()?(this.copy(t),this):(this.center.equals(t.center)===!0?this.radius=Math.max(this.radius,t.radius):(Kc.subVectors(t.center,this.center).setLength(t.radius),this.expandByPoint(Mr.copy(t.center).add(Kc)),this.expandByPoint(Mr.copy(t.center).sub(Kc))),this)}equals(t){return t.center.equals(this.center)&&t.radius===this.radius}clone(){return new this.constructor().copy(this)}}const rs=new D,Xc=new D,ga=new D,Rs=new D,qc=new D,_a=new D,$c=new D;class Dc{constructor(t=new D,e=new D(0,0,-1)){this.origin=t,this.direction=e}set(t,e){return this.origin.copy(t),this.direction.copy(e),this}copy(t){return this.origin.copy(t.origin),this.direction.copy(t.direction),this}at(t,e){return e.copy(this.origin).addScaledVector(this.direction,t)}lookAt(t){return this.direction.copy(t).sub(this.origin).normalize(),this}recast(t){return this.origin.copy(this.at(t,rs)),this}closestPointToPoint(t,e){e.subVectors(t,this.origin);const n=e.dot(this.direction);return n<0?e.copy(this.origin):e.copy(this.origin).addScaledVector(this.direction,n)}distanceToPoint(t){return Math.sqrt(this.distanceSqToPoint(t))}distanceSqToPoint(t){const e=rs.subVectors(t,this.origin).dot(this.direction);return e<0?this.origin.distanceToSquared(t):(rs.copy(this.origin).addScaledVector(this.direction,e),rs.distanceToSquared(t))}distanceSqToSegment(t,e,n,s){Xc.copy(t).add(e).multiplyScalar(.5),ga.copy(e).sub(t).normalize(),Rs.copy(this.origin).sub(Xc);const o=t.distanceTo(e)*.5,a=-this.direction.dot(ga),r=Rs.dot(this.direction),c=-Rs.dot(ga),l=Rs.lengthSq(),u=Math.abs(1-a*a);let d,f,h,p;if(u>0)if(d=a*c-r,f=a*r-c,p=o*u,d>=0)if(f>=-p)if(f<=p){const _=1/u;d*=_,f*=_,h=d*(d+a*f+2*r)+f*(a*d+f+2*c)+l}else f=o,d=Math.max(0,-(a*f+r)),h=-d*d+f*(f+2*c)+l;else f=-o,d=Math.max(0,-(a*f+r)),h=-d*d+f*(f+2*c)+l;else f<=-p?(d=Math.max(0,-(-a*o+r)),f=d>0?-o:Math.min(Math.max(-o,-c),o),h=-d*d+f*(f+2*c)+l):f<=p?(d=0,f=Math.min(Math.max(-o,-c),o),h=f*(f+2*c)+l):(d=Math.max(0,-(a*o+r)),f=d>0?o:Math.min(Math.max(-o,-c),o),h=-d*d+f*(f+2*c)+l);else f=a>0?-o:o,d=Math.max(0,-(a*f+r)),h=-d*d+f*(f+2*c)+l;return n&&n.copy(this.origin).addScaledVector(this.direction,d),s&&s.copy(Xc).addScaledVector(ga,f),h}intersectSphere(t,e){rs.subVectors(t.center,this.origin);const n=rs.dot(this.direction),s=rs.dot(rs)-n*n,o=t.radius*t.radius;if(s>o)return null;const a=Math.sqrt(o-s),r=n-a,c=n+a;return c<0?null:r<0?this.at(c,e):this.at(r,e)}intersectsSphere(t){return this.distanceSqToPoint(t.center)<=t.radius*t.radius}distanceToPlane(t){const e=t.normal.dot(this.direction);if(e===0)return t.distanceToPoint(this.origin)===0?0:null;const n=-(this.origin.dot(t.normal)+t.constant)/e;return n>=0?n:null}intersectPlane(t,e){const n=this.distanceToPlane(t);return n===null?null:this.at(n,e)}intersectsPlane(t){const e=t.distanceToPoint(this.origin);return e===0||t.normal.dot(this.direction)*e<0}intersectBox(t,e){let n,s,o,a,r,c;const l=1/this.direction.x,u=1/this.direction.y,d=1/this.direction.z,f=this.origin;return l>=0?(n=(t.min.x-f.x)*l,s=(t.max.x-f.x)*l):(n=(t.max.x-f.x)*l,s=(t.min.x-f.x)*l),u>=0?(o=(t.min.y-f.y)*u,a=(t.max.y-f.y)*u):(o=(t.max.y-f.y)*u,a=(t.min.y-f.y)*u),n>a||o>s||((o>n||isNaN(n))&&(n=o),(a<s||isNaN(s))&&(s=a),d>=0?(r=(t.min.z-f.z)*d,c=(t.max.z-f.z)*d):(r=(t.max.z-f.z)*d,c=(t.min.z-f.z)*d),n>c||r>s)||((r>n||n!==n)&&(n=r),(c<s||s!==s)&&(s=c),s<0)?null:this.at(n>=0?n:s,e)}intersectsBox(t){return this.intersectBox(t,rs)!==null}intersectTriangle(t,e,n,s,o){qc.subVectors(e,t),_a.subVectors(n,t),$c.crossVectors(qc,_a);let a=this.direction.dot($c),r;if(a>0){if(s)return null;r=1}else if(a<0)r=-1,a=-a;else return null;Rs.subVectors(this.origin,t);const c=r*this.direction.dot(_a.crossVectors(Rs,_a));if(c<0)return null;const l=r*this.direction.dot(qc.cross(Rs));if(l<0||c+l>a)return null;const u=-r*Rs.dot($c);return u<0?null:this.at(u/a,o)}applyMatrix4(t){return this.origin.applyMatrix4(t),this.direction.transformDirection(t),this}equals(t){return t.origin.equals(this.origin)&&t.direction.equals(this.direction)}clone(){return new this.constructor().copy(this)}}class Nt{constructor(t,e,n,s,o,a,r,c,l,u,d,f,h,p,_,m){Nt.prototype.isMatrix4=!0,this.elements=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1],t!==void 0&&this.set(t,e,n,s,o,a,r,c,l,u,d,f,h,p,_,m)}set(t,e,n,s,o,a,r,c,l,u,d,f,h,p,_,m){const g=this.elements;return g[0]=t,g[4]=e,g[8]=n,g[12]=s,g[1]=o,g[5]=a,g[9]=r,g[13]=c,g[2]=l,g[6]=u,g[10]=d,g[14]=f,g[3]=h,g[7]=p,g[11]=_,g[15]=m,this}identity(){return this.set(1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1),this}clone(){return new Nt().fromArray(this.elements)}copy(t){const e=this.elements,n=t.elements;return e[0]=n[0],e[1]=n[1],e[2]=n[2],e[3]=n[3],e[4]=n[4],e[5]=n[5],e[6]=n[6],e[7]=n[7],e[8]=n[8],e[9]=n[9],e[10]=n[10],e[11]=n[11],e[12]=n[12],e[13]=n[13],e[14]=n[14],e[15]=n[15],this}copyPosition(t){const e=this.elements,n=t.elements;return e[12]=n[12],e[13]=n[13],e[14]=n[14],this}setFromMatrix3(t){const e=t.elements;return this.set(e[0],e[3],e[6],0,e[1],e[4],e[7],0,e[2],e[5],e[8],0,0,0,0,1),this}extractBasis(t,e,n){return t.setFromMatrixColumn(this,0),e.setFromMatrixColumn(this,1),n.setFromMatrixColumn(this,2),this}makeBasis(t,e,n){return this.set(t.x,e.x,n.x,0,t.y,e.y,n.y,0,t.z,e.z,n.z,0,0,0,0,1),this}extractRotation(t){const e=this.elements,n=t.elements,s=1/yo.setFromMatrixColumn(t,0).length(),o=1/yo.setFromMatrixColumn(t,1).length(),a=1/yo.setFromMatrixColumn(t,2).length();return e[0]=n[0]*s,e[1]=n[1]*s,e[2]=n[2]*s,e[3]=0,e[4]=n[4]*o,e[5]=n[5]*o,e[6]=n[6]*o,e[7]=0,e[8]=n[8]*a,e[9]=n[9]*a,e[10]=n[10]*a,e[11]=0,e[12]=0,e[13]=0,e[14]=0,e[15]=1,this}makeRotationFromEuler(t){const e=this.elements,n=t.x,s=t.y,o=t.z,a=Math.cos(n),r=Math.sin(n),c=Math.cos(s),l=Math.sin(s),u=Math.cos(o),d=Math.sin(o);if(t.order==="XYZ"){const f=a*u,h=a*d,p=r*u,_=r*d;e[0]=c*u,e[4]=-c*d,e[8]=l,e[1]=h+p*l,e[5]=f-_*l,e[9]=-r*c,e[2]=_-f*l,e[6]=p+h*l,e[10]=a*c}else if(t.order==="YXZ"){const f=c*u,h=c*d,p=l*u,_=l*d;e[0]=f+_*r,e[4]=p*r-h,e[8]=a*l,e[1]=a*d,e[5]=a*u,e[9]=-r,e[2]=h*r-p,e[6]=_+f*r,e[10]=a*c}else if(t.order==="ZXY"){const f=c*u,h=c*d,p=l*u,_=l*d;e[0]=f-_*r,e[4]=-a*d,e[8]=p+h*r,e[1]=h+p*r,e[5]=a*u,e[9]=_-f*r,e[2]=-a*l,e[6]=r,e[10]=a*c}else if(t.order==="ZYX"){const f=a*u,h=a*d,p=r*u,_=r*d;e[0]=c*u,e[4]=p*l-h,e[8]=f*l+_,e[1]=c*d,e[5]=_*l+f,e[9]=h*l-p,e[2]=-l,e[6]=r*c,e[10]=a*c}else if(t.order==="YZX"){const f=a*c,h=a*l,p=r*c,_=r*l;e[0]=c*u,e[4]=_-f*d,e[8]=p*d+h,e[1]=d,e[5]=a*u,e[9]=-r*u,e[2]=-l*u,e[6]=h*d+p,e[10]=f-_*d}else if(t.order==="XZY"){const f=a*c,h=a*l,p=r*c,_=r*l;e[0]=c*u,e[4]=-d,e[8]=l*u,e[1]=f*d+_,e[5]=a*u,e[9]=h*d-p,e[2]=p*d-h,e[6]=r*u,e[10]=_*d+f}return e[3]=0,e[7]=0,e[11]=0,e[12]=0,e[13]=0,e[14]=0,e[15]=1,this}makeRotationFromQuaternion(t){return this.compose(p0,t,m0)}lookAt(t,e,n){const s=this.elements;return Zn.subVectors(t,e),Zn.lengthSq()===0&&(Zn.z=1),Zn.normalize(),bs.crossVectors(n,Zn),bs.lengthSq()===0&&(Math.abs(n.z)===1?Zn.x+=1e-4:Zn.z+=1e-4,Zn.normalize(),bs.crossVectors(n,Zn)),bs.normalize(),va.crossVectors(Zn,bs),s[0]=bs.x,s[4]=va.x,s[8]=Zn.x,s[1]=bs.y,s[5]=va.y,s[9]=Zn.y,s[2]=bs.z,s[6]=va.z,s[10]=Zn.z,this}multiply(t){return this.multiplyMatrices(this,t)}premultiply(t){return this.multiplyMatrices(t,this)}multiplyMatrices(t,e){const n=t.elements,s=e.elements,o=this.elements,a=n[0],r=n[4],c=n[8],l=n[12],u=n[1],d=n[5],f=n[9],h=n[13],p=n[2],_=n[6],m=n[10],g=n[14],S=n[3],x=n[7],M=n[11],I=n[15],P=s[0],U=s[4],w=s[8],T=s[12],A=s[1],b=s[5],E=s[9],y=s[13],v=s[2],C=s[6],G=s[10],N=s[14],R=s[3],L=s[7],F=s[11],Y=s[15];return o[0]=a*P+r*A+c*v+l*R,o[4]=a*U+r*b+c*C+l*L,o[8]=a*w+r*E+c*G+l*F,o[12]=a*T+r*y+c*N+l*Y,o[1]=u*P+d*A+f*v+h*R,o[5]=u*U+d*b+f*C+h*L,o[9]=u*w+d*E+f*G+h*F,o[13]=u*T+d*y+f*N+h*Y,o[2]=p*P+_*A+m*v+g*R,o[6]=p*U+_*b+m*C+g*L,o[10]=p*w+_*E+m*G+g*F,o[14]=p*T+_*y+m*N+g*Y,o[3]=S*P+x*A+M*v+I*R,o[7]=S*U+x*b+M*C+I*L,o[11]=S*w+x*E+M*G+I*F,o[15]=S*T+x*y+M*N+I*Y,this}multiplyScalar(t){const e=this.elements;return e[0]*=t,e[4]*=t,e[8]*=t,e[12]*=t,e[1]*=t,e[5]*=t,e[9]*=t,e[13]*=t,e[2]*=t,e[6]*=t,e[10]*=t,e[14]*=t,e[3]*=t,e[7]*=t,e[11]*=t,e[15]*=t,this}determinant(){const t=this.elements,e=t[0],n=t[4],s=t[8],o=t[12],a=t[1],r=t[5],c=t[9],l=t[13],u=t[2],d=t[6],f=t[10],h=t[14],p=t[3],_=t[7],m=t[11],g=t[15];return p*(+o*c*d-s*l*d-o*r*f+n*l*f+s*r*h-n*c*h)+_*(+e*c*h-e*l*f+o*a*f-s*a*h+s*l*u-o*c*u)+m*(+e*l*d-e*r*h-o*a*d+n*a*h+o*r*u-n*l*u)+g*(-s*r*u-e*c*d+e*r*f+s*a*d-n*a*f+n*c*u)}transpose(){const t=this.elements;let e;return e=t[1],t[1]=t[4],t[4]=e,e=t[2],t[2]=t[8],t[8]=e,e=t[6],t[6]=t[9],t[9]=e,e=t[3],t[3]=t[12],t[12]=e,e=t[7],t[7]=t[13],t[13]=e,e=t[11],t[11]=t[14],t[14]=e,this}setPosition(t,e,n){const s=this.elements;return t.isVector3?(s[12]=t.x,s[13]=t.y,s[14]=t.z):(s[12]=t,s[13]=e,s[14]=n),this}invert(){const t=this.elements,e=t[0],n=t[1],s=t[2],o=t[3],a=t[4],r=t[5],c=t[6],l=t[7],u=t[8],d=t[9],f=t[10],h=t[11],p=t[12],_=t[13],m=t[14],g=t[15],S=d*m*l-_*f*l+_*c*h-r*m*h-d*c*g+r*f*g,x=p*f*l-u*m*l-p*c*h+a*m*h+u*c*g-a*f*g,M=u*_*l-p*d*l+p*r*h-a*_*h-u*r*g+a*d*g,I=p*d*c-u*_*c-p*r*f+a*_*f+u*r*m-a*d*m,P=e*S+n*x+s*M+o*I;if(P===0)return this.set(0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0);const U=1/P;return t[0]=S*U,t[1]=(_*f*o-d*m*o-_*s*h+n*m*h+d*s*g-n*f*g)*U,t[2]=(r*m*o-_*c*o+_*s*l-n*m*l-r*s*g+n*c*g)*U,t[3]=(d*c*o-r*f*o-d*s*l+n*f*l+r*s*h-n*c*h)*U,t[4]=x*U,t[5]=(u*m*o-p*f*o+p*s*h-e*m*h-u*s*g+e*f*g)*U,t[6]=(p*c*o-a*m*o-p*s*l+e*m*l+a*s*g-e*c*g)*U,t[7]=(a*f*o-u*c*o+u*s*l-e*f*l-a*s*h+e*c*h)*U,t[8]=M*U,t[9]=(p*d*o-u*_*o-p*n*h+e*_*h+u*n*g-e*d*g)*U,t[10]=(a*_*o-p*r*o+p*n*l-e*_*l-a*n*g+e*r*g)*U,t[11]=(u*r*o-a*d*o-u*n*l+e*d*l+a*n*h-e*r*h)*U,t[12]=I*U,t[13]=(u*_*s-p*d*s+p*n*f-e*_*f-u*n*m+e*d*m)*U,t[14]=(p*r*s-a*_*s-p*n*c+e*_*c+a*n*m-e*r*m)*U,t[15]=(a*d*s-u*r*s+u*n*c-e*d*c-a*n*f+e*r*f)*U,this}scale(t){const e=this.elements,n=t.x,s=t.y,o=t.z;return e[0]*=n,e[4]*=s,e[8]*=o,e[1]*=n,e[5]*=s,e[9]*=o,e[2]*=n,e[6]*=s,e[10]*=o,e[3]*=n,e[7]*=s,e[11]*=o,this}getMaxScaleOnAxis(){const t=this.elements,e=t[0]*t[0]+t[1]*t[1]+t[2]*t[2],n=t[4]*t[4]+t[5]*t[5]+t[6]*t[6],s=t[8]*t[8]+t[9]*t[9]+t[10]*t[10];return Math.sqrt(Math.max(e,n,s))}makeTranslation(t,e,n){return t.isVector3?this.set(1,0,0,t.x,0,1,0,t.y,0,0,1,t.z,0,0,0,1):this.set(1,0,0,t,0,1,0,e,0,0,1,n,0,0,0,1),this}makeRotationX(t){const e=Math.cos(t),n=Math.sin(t);return this.set(1,0,0,0,0,e,-n,0,0,n,e,0,0,0,0,1),this}makeRotationY(t){const e=Math.cos(t),n=Math.sin(t);return this.set(e,0,n,0,0,1,0,0,-n,0,e,0,0,0,0,1),this}makeRotationZ(t){const e=Math.cos(t),n=Math.sin(t);return this.set(e,-n,0,0,n,e,0,0,0,0,1,0,0,0,0,1),this}makeRotationAxis(t,e){const n=Math.cos(e),s=Math.sin(e),o=1-n,a=t.x,r=t.y,c=t.z,l=o*a,u=o*r;return this.set(l*a+n,l*r-s*c,l*c+s*r,0,l*r+s*c,u*r+n,u*c-s*a,0,l*c-s*r,u*c+s*a,o*c*c+n,0,0,0,0,1),this}makeScale(t,e,n){return this.set(t,0,0,0,0,e,0,0,0,0,n,0,0,0,0,1),this}makeShear(t,e,n,s,o,a){return this.set(1,n,o,0,t,1,a,0,e,s,1,0,0,0,0,1),this}compose(t,e,n){const s=this.elements,o=e._x,a=e._y,r=e._z,c=e._w,l=o+o,u=a+a,d=r+r,f=o*l,h=o*u,p=o*d,_=a*u,m=a*d,g=r*d,S=c*l,x=c*u,M=c*d,I=n.x,P=n.y,U=n.z;return s[0]=(1-(_+g))*I,s[1]=(h+M)*I,s[2]=(p-x)*I,s[3]=0,s[4]=(h-M)*P,s[5]=(1-(f+g))*P,s[6]=(m+S)*P,s[7]=0,s[8]=(p+x)*U,s[9]=(m-S)*U,s[10]=(1-(f+_))*U,s[11]=0,s[12]=t.x,s[13]=t.y,s[14]=t.z,s[15]=1,this}decompose(t,e,n){const s=this.elements;let o=yo.set(s[0],s[1],s[2]).length();const a=yo.set(s[4],s[5],s[6]).length(),r=yo.set(s[8],s[9],s[10]).length();this.determinant()<0&&(o=-o),t.x=s[12],t.y=s[13],t.z=s[14],Ii.copy(this);const l=1/o,u=1/a,d=1/r;return Ii.elements[0]*=l,Ii.elements[1]*=l,Ii.elements[2]*=l,Ii.elements[4]*=u,Ii.elements[5]*=u,Ii.elements[6]*=u,Ii.elements[8]*=d,Ii.elements[9]*=d,Ii.elements[10]*=d,e.setFromRotationMatrix(Ii),n.x=o,n.y=a,n.z=r,this}makePerspective(t,e,n,s,o,a,r=2e3){const c=this.elements,l=2*o/(e-t),u=2*o/(n-s),d=(e+t)/(e-t),f=(n+s)/(n-s);let h,p;if(r===2e3)h=-(a+o)/(a-o),p=-2*a*o/(a-o);else if(r===2001)h=-a/(a-o),p=-a*o/(a-o);else throw new Error("THREE.Matrix4.makePerspective(): Invalid coordinate system: "+r);return c[0]=l,c[4]=0,c[8]=d,c[12]=0,c[1]=0,c[5]=u,c[9]=f,c[13]=0,c[2]=0,c[6]=0,c[10]=h,c[14]=p,c[3]=0,c[7]=0,c[11]=-1,c[15]=0,this}makeOrthographic(t,e,n,s,o,a,r=2e3){const c=this.elements,l=1/(e-t),u=1/(n-s),d=1/(a-o),f=(e+t)*l,h=(n+s)*u;let p,_;if(r===2e3)p=(a+o)*d,_=-2*d;else if(r===2001)p=o*d,_=-1*d;else throw new Error("THREE.Matrix4.makeOrthographic(): Invalid coordinate system: "+r);return c[0]=2*l,c[4]=0,c[8]=0,c[12]=-f,c[1]=0,c[5]=2*u,c[9]=0,c[13]=-h,c[2]=0,c[6]=0,c[10]=_,c[14]=-p,c[3]=0,c[7]=0,c[11]=0,c[15]=1,this}equals(t){const e=this.elements,n=t.elements;for(let s=0;s<16;s++)if(e[s]!==n[s])return!1;return!0}fromArray(t,e=0){for(let n=0;n<16;n++)this.elements[n]=t[n+e];return this}toArray(t=[],e=0){const n=this.elements;return t[e]=n[0],t[e+1]=n[1],t[e+2]=n[2],t[e+3]=n[3],t[e+4]=n[4],t[e+5]=n[5],t[e+6]=n[6],t[e+7]=n[7],t[e+8]=n[8],t[e+9]=n[9],t[e+10]=n[10],t[e+11]=n[11],t[e+12]=n[12],t[e+13]=n[13],t[e+14]=n[14],t[e+15]=n[15],t}}const yo=new D,Ii=new Nt,p0=new D(0,0,0),m0=new D(1,1,1),bs=new D,va=new D,Zn=new D,Ku=new Nt,Xu=new Re;class en{constructor(t=0,e=0,n=0,s=en.DEFAULT_ORDER){this.isEuler=!0,this._x=t,this._y=e,this._z=n,this._order=s}get x(){return this._x}set x(t){this._x=t,this._onChangeCallback()}get y(){return this._y}set y(t){this._y=t,this._onChangeCallback()}get z(){return this._z}set z(t){this._z=t,this._onChangeCallback()}get order(){return this._order}set order(t){this._order=t,this._onChangeCallback()}set(t,e,n,s=this._order){return this._x=t,this._y=e,this._z=n,this._order=s,this._onChangeCallback(),this}clone(){return new this.constructor(this._x,this._y,this._z,this._order)}copy(t){return this._x=t._x,this._y=t._y,this._z=t._z,this._order=t._order,this._onChangeCallback(),this}setFromRotationMatrix(t,e=this._order,n=!0){const s=t.elements,o=s[0],a=s[4],r=s[8],c=s[1],l=s[5],u=s[9],d=s[2],f=s[6],h=s[10];switch(e){case"XYZ":this._y=Math.asin(ae(r,-1,1)),Math.abs(r)<.9999999?(this._x=Math.atan2(-u,h),this._z=Math.atan2(-a,o)):(this._x=Math.atan2(f,l),this._z=0);break;case"YXZ":this._x=Math.asin(-ae(u,-1,1)),Math.abs(u)<.9999999?(this._y=Math.atan2(r,h),this._z=Math.atan2(c,l)):(this._y=Math.atan2(-d,o),this._z=0);break;case"ZXY":this._x=Math.asin(ae(f,-1,1)),Math.abs(f)<.9999999?(this._y=Math.atan2(-d,h),this._z=Math.atan2(-a,l)):(this._y=0,this._z=Math.atan2(c,o));break;case"ZYX":this._y=Math.asin(-ae(d,-1,1)),Math.abs(d)<.9999999?(this._x=Math.atan2(f,h),this._z=Math.atan2(c,o)):(this._x=0,this._z=Math.atan2(-a,l));break;case"YZX":this._z=Math.asin(ae(c,-1,1)),Math.abs(c)<.9999999?(this._x=Math.atan2(-u,l),this._y=Math.atan2(-d,o)):(this._x=0,this._y=Math.atan2(r,h));break;case"XZY":this._z=Math.asin(-ae(a,-1,1)),Math.abs(a)<.9999999?(this._x=Math.atan2(f,l),this._y=Math.atan2(r,o)):(this._x=Math.atan2(-u,h),this._y=0);break;default:console.warn("THREE.Euler: .setFromRotationMatrix() encountered an unknown order: "+e)}return this._order=e,n===!0&&this._onChangeCallback(),this}setFromQuaternion(t,e,n){return Ku.makeRotationFromQuaternion(t),this.setFromRotationMatrix(Ku,e,n)}setFromVector3(t,e=this._order){return this.set(t.x,t.y,t.z,e)}reorder(t){return Xu.setFromEuler(this),this.setFromQuaternion(Xu,t)}equals(t){return t._x===this._x&&t._y===this._y&&t._z===this._z&&t._order===this._order}fromArray(t){return this._x=t[0],this._y=t[1],this._z=t[2],t[3]!==void 0&&(this._order=t[3]),this._onChangeCallback(),this}toArray(t=[],e=0){return t[e]=this._x,t[e+1]=this._y,t[e+2]=this._z,t[e+3]=this._order,t}_onChange(t){return this._onChangeCallback=t,this}_onChangeCallback(){}*[Symbol.iterator](){yield this._x,yield this._y,yield this._z,yield this._order}}en.DEFAULT_ORDER="XYZ";class mu{constructor(){this.mask=1}set(t){this.mask=(1<<t|0)>>>0}enable(t){this.mask|=1<<t|0}enableAll(){this.mask=-1}toggle(t){this.mask^=1<<t|0}disable(t){this.mask&=~(1<<t|0)}disableAll(){this.mask=0}test(t){return(this.mask&t.mask)!==0}isEnabled(t){return(this.mask&(1<<t|0))!==0}}let g0=0;const qu=new D,To=new Re,as=new Nt,xa=new D,Sr=new D,_0=new D,v0=new Re,$u=new D(1,0,0),Zu=new D(0,1,0),Qu=new D(0,0,1),ju={type:"added"},x0={type:"removed"},Eo={type:"childadded",child:null},Zc={type:"childremoved",child:null};class ke extends mr{constructor(){super(),this.isObject3D=!0,Object.defineProperty(this,"id",{value:g0++}),this.uuid=Ms(),this.name="",this.type="Object3D",this.parent=null,this.children=[],this.up=ke.DEFAULT_UP.clone();const t=new D,e=new en,n=new Re,s=new D(1,1,1);function o(){n.setFromEuler(e,!1)}function a(){e.setFromQuaternion(n,void 0,!1)}e._onChange(o),n._onChange(a),Object.defineProperties(this,{position:{configurable:!0,enumerable:!0,value:t},rotation:{configurable:!0,enumerable:!0,value:e},quaternion:{configurable:!0,enumerable:!0,value:n},scale:{configurable:!0,enumerable:!0,value:s},modelViewMatrix:{value:new Nt},normalMatrix:{value:new ie}}),this.matrix=new Nt,this.matrixWorld=new Nt,this.matrixAutoUpdate=ke.DEFAULT_MATRIX_AUTO_UPDATE,this.matrixWorldAutoUpdate=ke.DEFAULT_MATRIX_WORLD_AUTO_UPDATE,this.matrixWorldNeedsUpdate=!1,this.layers=new mu,this.visible=!0,this.castShadow=!1,this.receiveShadow=!1,this.frustumCulled=!0,this.renderOrder=0,this.animations=[],this.userData={}}onBeforeShadow(){}onAfterShadow(){}onBeforeRender(){}onAfterRender(){}applyMatrix4(t){this.matrixAutoUpdate&&this.updateMatrix(),this.matrix.premultiply(t),this.matrix.decompose(this.position,this.quaternion,this.scale)}applyQuaternion(t){return this.quaternion.premultiply(t),this}setRotationFromAxisAngle(t,e){this.quaternion.setFromAxisAngle(t,e)}setRotationFromEuler(t){this.quaternion.setFromEuler(t,!0)}setRotationFromMatrix(t){this.quaternion.setFromRotationMatrix(t)}setRotationFromQuaternion(t){this.quaternion.copy(t)}rotateOnAxis(t,e){return To.setFromAxisAngle(t,e),this.quaternion.multiply(To),this}rotateOnWorldAxis(t,e){return To.setFromAxisAngle(t,e),this.quaternion.premultiply(To),this}rotateX(t){return this.rotateOnAxis($u,t)}rotateY(t){return this.rotateOnAxis(Zu,t)}rotateZ(t){return this.rotateOnAxis(Qu,t)}translateOnAxis(t,e){return qu.copy(t).applyQuaternion(this.quaternion),this.position.add(qu.multiplyScalar(e)),this}translateX(t){return this.translateOnAxis($u,t)}translateY(t){return this.translateOnAxis(Zu,t)}translateZ(t){return this.translateOnAxis(Qu,t)}localToWorld(t){return this.updateWorldMatrix(!0,!1),t.applyMatrix4(this.matrixWorld)}worldToLocal(t){return this.updateWorldMatrix(!0,!1),t.applyMatrix4(as.copy(this.matrixWorld).invert())}lookAt(t,e,n){t.isVector3?xa.copy(t):xa.set(t,e,n);const s=this.parent;this.updateWorldMatrix(!0,!1),Sr.setFromMatrixPosition(this.matrixWorld),this.isCamera||this.isLight?as.lookAt(Sr,xa,this.up):as.lookAt(xa,Sr,this.up),this.quaternion.setFromRotationMatrix(as),s&&(as.extractRotation(s.matrixWorld),To.setFromRotationMatrix(as),this.quaternion.premultiply(To.invert()))}add(t){if(arguments.length>1){for(let e=0;e<arguments.length;e++)this.add(arguments[e]);return this}return t===this?(console.error("THREE.Object3D.add: object can't be added as a child of itself.",t),this):(t&&t.isObject3D?(t.removeFromParent(),t.parent=this,this.children.push(t),t.dispatchEvent(ju),Eo.child=t,this.dispatchEvent(Eo),Eo.child=null):console.error("THREE.Object3D.add: object not an instance of THREE.Object3D.",t),this)}remove(t){if(arguments.length>1){for(let n=0;n<arguments.length;n++)this.remove(arguments[n]);return this}const e=this.children.indexOf(t);return e!==-1&&(t.parent=null,this.children.splice(e,1),t.dispatchEvent(x0),Zc.child=t,this.dispatchEvent(Zc),Zc.child=null),this}removeFromParent(){const t=this.parent;return t!==null&&t.remove(this),this}clear(){return this.remove(...this.children)}attach(t){return this.updateWorldMatrix(!0,!1),as.copy(this.matrixWorld).invert(),t.parent!==null&&(t.parent.updateWorldMatrix(!0,!1),as.multiply(t.parent.matrixWorld)),t.applyMatrix4(as),t.removeFromParent(),t.parent=this,this.children.push(t),t.updateWorldMatrix(!1,!0),t.dispatchEvent(ju),Eo.child=t,this.dispatchEvent(Eo),Eo.child=null,this}getObjectById(t){return this.getObjectByProperty("id",t)}getObjectByName(t){return this.getObjectByProperty("name",t)}getObjectByProperty(t,e){if(this[t]===e)return this;for(let n=0,s=this.children.length;n<s;n++){const a=this.children[n].getObjectByProperty(t,e);if(a!==void 0)return a}}getObjectsByProperty(t,e,n=[]){this[t]===e&&n.push(this);const s=this.children;for(let o=0,a=s.length;o<a;o++)s[o].getObjectsByProperty(t,e,n);return n}getWorldPosition(t){return this.updateWorldMatrix(!0,!1),t.setFromMatrixPosition(this.matrixWorld)}getWorldQuaternion(t){return this.updateWorldMatrix(!0,!1),this.matrixWorld.decompose(Sr,t,_0),t}getWorldScale(t){return this.updateWorldMatrix(!0,!1),this.matrixWorld.decompose(Sr,v0,t),t}getWorldDirection(t){this.updateWorldMatrix(!0,!1);const e=this.matrixWorld.elements;return t.set(e[8],e[9],e[10]).normalize()}raycast(){}traverse(t){t(this);const e=this.children;for(let n=0,s=e.length;n<s;n++)e[n].traverse(t)}traverseVisible(t){if(this.visible===!1)return;t(this);const e=this.children;for(let n=0,s=e.length;n<s;n++)e[n].traverseVisible(t)}traverseAncestors(t){const e=this.parent;e!==null&&(t(e),e.traverseAncestors(t))}updateMatrix(){this.matrix.compose(this.position,this.quaternion,this.scale),this.matrixWorldNeedsUpdate=!0}updateMatrixWorld(t){this.matrixAutoUpdate&&this.updateMatrix(),(this.matrixWorldNeedsUpdate||t)&&(this.matrixWorldAutoUpdate===!0&&(this.parent===null?this.matrixWorld.copy(this.matrix):this.matrixWorld.multiplyMatrices(this.parent.matrixWorld,this.matrix)),this.matrixWorldNeedsUpdate=!1,t=!0);const e=this.children;for(let n=0,s=e.length;n<s;n++)e[n].updateMatrixWorld(t)}updateWorldMatrix(t,e){const n=this.parent;if(t===!0&&n!==null&&n.updateWorldMatrix(!0,!1),this.matrixAutoUpdate&&this.updateMatrix(),this.matrixWorldAutoUpdate===!0&&(this.parent===null?this.matrixWorld.copy(this.matrix):this.matrixWorld.multiplyMatrices(this.parent.matrixWorld,this.matrix)),e===!0){const s=this.children;for(let o=0,a=s.length;o<a;o++)s[o].updateWorldMatrix(!1,!0)}}toJSON(t){const e=t===void 0||typeof t=="string",n={};e&&(t={geometries:{},materials:{},textures:{},images:{},shapes:{},skeletons:{},animations:{},nodes:{}},n.metadata={version:4.6,type:"Object",generator:"Object3D.toJSON"});const s={};s.uuid=this.uuid,s.type=this.type,this.name!==""&&(s.name=this.name),this.castShadow===!0&&(s.castShadow=!0),this.receiveShadow===!0&&(s.receiveShadow=!0),this.visible===!1&&(s.visible=!1),this.frustumCulled===!1&&(s.frustumCulled=!1),this.renderOrder!==0&&(s.renderOrder=this.renderOrder),Object.keys(this.userData).length>0&&(s.userData=this.userData),s.layers=this.layers.mask,s.matrix=this.matrix.toArray(),s.up=this.up.toArray(),this.matrixAutoUpdate===!1&&(s.matrixAutoUpdate=!1),this.isInstancedMesh&&(s.type="InstancedMesh",s.count=this.count,s.instanceMatrix=this.instanceMatrix.toJSON(),this.instanceColor!==null&&(s.instanceColor=this.instanceColor.toJSON())),this.isBatchedMesh&&(s.type="BatchedMesh",s.perObjectFrustumCulled=this.perObjectFrustumCulled,s.sortObjects=this.sortObjects,s.drawRanges=this._drawRanges,s.reservedRanges=this._reservedRanges,s.visibility=this._visibility,s.active=this._active,s.bounds=this._bounds.map(r=>({boxInitialized:r.boxInitialized,boxMin:r.box.min.toArray(),boxMax:r.box.max.toArray(),sphereInitialized:r.sphereInitialized,sphereRadius:r.sphere.radius,sphereCenter:r.sphere.center.toArray()})),s.maxInstanceCount=this._maxInstanceCount,s.maxVertexCount=this._maxVertexCount,s.maxIndexCount=this._maxIndexCount,s.geometryInitialized=this._geometryInitialized,s.geometryCount=this._geometryCount,s.matricesTexture=this._matricesTexture.toJSON(t),this._colorsTexture!==null&&(s.colorsTexture=this._colorsTexture.toJSON(t)),this.boundingSphere!==null&&(s.boundingSphere={center:s.boundingSphere.center.toArray(),radius:s.boundingSphere.radius}),this.boundingBox!==null&&(s.boundingBox={min:s.boundingBox.min.toArray(),max:s.boundingBox.max.toArray()}));function o(r,c){return r[c.uuid]===void 0&&(r[c.uuid]=c.toJSON(t)),c.uuid}if(this.isScene)this.background&&(this.background.isColor?s.background=this.background.toJSON():this.background.isTexture&&(s.background=this.background.toJSON(t).uuid)),this.environment&&this.environment.isTexture&&this.environment.isRenderTargetTexture!==!0&&(s.environment=this.environment.toJSON(t).uuid);else if(this.isMesh||this.isLine||this.isPoints){s.geometry=o(t.geometries,this.geometry);const r=this.geometry.parameters;if(r!==void 0&&r.shapes!==void 0){const c=r.shapes;if(Array.isArray(c))for(let l=0,u=c.length;l<u;l++){const d=c[l];o(t.shapes,d)}else o(t.shapes,c)}}if(this.isSkinnedMesh&&(s.bindMode=this.bindMode,s.bindMatrix=this.bindMatrix.toArray(),this.skeleton!==void 0&&(o(t.skeletons,this.skeleton),s.skeleton=this.skeleton.uuid)),this.material!==void 0)if(Array.isArray(this.material)){const r=[];for(let c=0,l=this.material.length;c<l;c++)r.push(o(t.materials,this.material[c]));s.material=r}else s.material=o(t.materials,this.material);if(this.children.length>0){s.children=[];for(let r=0;r<this.children.length;r++)s.children.push(this.children[r].toJSON(t).object)}if(this.animations.length>0){s.animations=[];for(let r=0;r<this.animations.length;r++){const c=this.animations[r];s.animations.push(o(t.animations,c))}}if(e){const r=a(t.geometries),c=a(t.materials),l=a(t.textures),u=a(t.images),d=a(t.shapes),f=a(t.skeletons),h=a(t.animations),p=a(t.nodes);r.length>0&&(n.geometries=r),c.length>0&&(n.materials=c),l.length>0&&(n.textures=l),u.length>0&&(n.images=u),d.length>0&&(n.shapes=d),f.length>0&&(n.skeletons=f),h.length>0&&(n.animations=h),p.length>0&&(n.nodes=p)}return n.object=s,n;function a(r){const c=[];for(const l in r){const u=r[l];delete u.metadata,c.push(u)}return c}}clone(t){return new this.constructor().copy(this,t)}copy(t,e=!0){if(this.name=t.name,this.up.copy(t.up),this.position.copy(t.position),this.rotation.order=t.rotation.order,this.quaternion.copy(t.quaternion),this.scale.copy(t.scale),this.matrix.copy(t.matrix),this.matrixWorld.copy(t.matrixWorld),this.matrixAutoUpdate=t.matrixAutoUpdate,this.matrixWorldAutoUpdate=t.matrixWorldAutoUpdate,this.matrixWorldNeedsUpdate=t.matrixWorldNeedsUpdate,this.layers.mask=t.layers.mask,this.visible=t.visible,this.castShadow=t.castShadow,this.receiveShadow=t.receiveShadow,this.frustumCulled=t.frustumCulled,this.renderOrder=t.renderOrder,this.animations=t.animations.slice(),this.userData=JSON.parse(JSON.stringify(t.userData)),e===!0)for(let n=0;n<t.children.length;n++){const s=t.children[n];this.add(s.clone())}return this}}ke.DEFAULT_UP=new D(0,1,0);ke.DEFAULT_MATRIX_AUTO_UPDATE=!0;ke.DEFAULT_MATRIX_WORLD_AUTO_UPDATE=!0;const Di=new D,cs=new D,Qc=new D,ls=new D,Ao=new D,Ro=new D,Ju=new D,jc=new D,Jc=new D,tl=new D,el=new be,nl=new be,il=new be;class Ri{constructor(t=new D,e=new D,n=new D){this.a=t,this.b=e,this.c=n}static getNormal(t,e,n,s){s.subVectors(n,e),Di.subVectors(t,e),s.cross(Di);const o=s.lengthSq();return o>0?s.multiplyScalar(1/Math.sqrt(o)):s.set(0,0,0)}static getBarycoord(t,e,n,s,o){Di.subVectors(s,e),cs.subVectors(n,e),Qc.subVectors(t,e);const a=Di.dot(Di),r=Di.dot(cs),c=Di.dot(Qc),l=cs.dot(cs),u=cs.dot(Qc),d=a*l-r*r;if(d===0)return o.set(0,0,0),null;const f=1/d,h=(l*c-r*u)*f,p=(a*u-r*c)*f;return o.set(1-h-p,p,h)}static containsPoint(t,e,n,s){return this.getBarycoord(t,e,n,s,ls)===null?!1:ls.x>=0&&ls.y>=0&&ls.x+ls.y<=1}static getInterpolation(t,e,n,s,o,a,r,c){return this.getBarycoord(t,e,n,s,ls)===null?(c.x=0,c.y=0,"z"in c&&(c.z=0),"w"in c&&(c.w=0),null):(c.setScalar(0),c.addScaledVector(o,ls.x),c.addScaledVector(a,ls.y),c.addScaledVector(r,ls.z),c)}static getInterpolatedAttribute(t,e,n,s,o,a){return el.setScalar(0),nl.setScalar(0),il.setScalar(0),el.fromBufferAttribute(t,e),nl.fromBufferAttribute(t,n),il.fromBufferAttribute(t,s),a.setScalar(0),a.addScaledVector(el,o.x),a.addScaledVector(nl,o.y),a.addScaledVector(il,o.z),a}static isFrontFacing(t,e,n,s){return Di.subVectors(n,e),cs.subVectors(t,e),Di.cross(cs).dot(s)<0}set(t,e,n){return this.a.copy(t),this.b.copy(e),this.c.copy(n),this}setFromPointsAndIndices(t,e,n,s){return this.a.copy(t[e]),this.b.copy(t[n]),this.c.copy(t[s]),this}setFromAttributeAndIndices(t,e,n,s){return this.a.fromBufferAttribute(t,e),this.b.fromBufferAttribute(t,n),this.c.fromBufferAttribute(t,s),this}clone(){return new this.constructor().copy(this)}copy(t){return this.a.copy(t.a),this.b.copy(t.b),this.c.copy(t.c),this}getArea(){return Di.subVectors(this.c,this.b),cs.subVectors(this.a,this.b),Di.cross(cs).length()*.5}getMidpoint(t){return t.addVectors(this.a,this.b).add(this.c).multiplyScalar(1/3)}getNormal(t){return Ri.getNormal(this.a,this.b,this.c,t)}getPlane(t){return t.setFromCoplanarPoints(this.a,this.b,this.c)}getBarycoord(t,e){return Ri.getBarycoord(t,this.a,this.b,this.c,e)}getInterpolation(t,e,n,s,o){return Ri.getInterpolation(t,this.a,this.b,this.c,e,n,s,o)}containsPoint(t){return Ri.containsPoint(t,this.a,this.b,this.c)}isFrontFacing(t){return Ri.isFrontFacing(this.a,this.b,this.c,t)}intersectsBox(t){return t.intersectsTriangle(this)}closestPointToPoint(t,e){const n=this.a,s=this.b,o=this.c;let a,r;Ao.subVectors(s,n),Ro.subVectors(o,n),jc.subVectors(t,n);const c=Ao.dot(jc),l=Ro.dot(jc);if(c<=0&&l<=0)return e.copy(n);Jc.subVectors(t,s);const u=Ao.dot(Jc),d=Ro.dot(Jc);if(u>=0&&d<=u)return e.copy(s);const f=c*d-u*l;if(f<=0&&c>=0&&u<=0)return a=c/(c-u),e.copy(n).addScaledVector(Ao,a);tl.subVectors(t,o);const h=Ao.dot(tl),p=Ro.dot(tl);if(p>=0&&h<=p)return e.copy(o);const _=h*l-c*p;if(_<=0&&l>=0&&p<=0)return r=l/(l-p),e.copy(n).addScaledVector(Ro,r);const m=u*p-h*d;if(m<=0&&d-u>=0&&h-p>=0)return Ju.subVectors(o,s),r=(d-u)/(d-u+(h-p)),e.copy(s).addScaledVector(Ju,r);const g=1/(m+_+f);return a=_*g,r=f*g,e.copy(n).addScaledVector(Ao,a).addScaledVector(Ro,r)}equals(t){return t.a.equals(this.a)&&t.b.equals(this.b)&&t.c.equals(this.c)}}const qh={aliceblue:15792383,antiquewhite:16444375,aqua:65535,aquamarine:8388564,azure:15794175,beige:16119260,bisque:16770244,black:0,blanchedalmond:16772045,blue:255,blueviolet:9055202,brown:10824234,burlywood:14596231,cadetblue:6266528,chartreuse:8388352,chocolate:13789470,coral:16744272,cornflowerblue:6591981,cornsilk:16775388,crimson:14423100,cyan:65535,darkblue:139,darkcyan:35723,darkgoldenrod:12092939,darkgray:11119017,darkgreen:25600,darkgrey:11119017,darkkhaki:12433259,darkmagenta:9109643,darkolivegreen:5597999,darkorange:16747520,darkorchid:10040012,darkred:9109504,darksalmon:15308410,darkseagreen:9419919,darkslateblue:4734347,darkslategray:3100495,darkslategrey:3100495,darkturquoise:52945,darkviolet:9699539,deeppink:16716947,deepskyblue:49151,dimgray:6908265,dimgrey:6908265,dodgerblue:2003199,firebrick:11674146,floralwhite:16775920,forestgreen:2263842,fuchsia:16711935,gainsboro:14474460,ghostwhite:16316671,gold:16766720,goldenrod:14329120,gray:8421504,green:32768,greenyellow:11403055,grey:8421504,honeydew:15794160,hotpink:16738740,indianred:13458524,indigo:4915330,ivory:16777200,khaki:15787660,lavender:15132410,lavenderblush:16773365,lawngreen:8190976,lemonchiffon:16775885,lightblue:11393254,lightcoral:15761536,lightcyan:14745599,lightgoldenrodyellow:16448210,lightgray:13882323,lightgreen:9498256,lightgrey:13882323,lightpink:16758465,lightsalmon:16752762,lightseagreen:2142890,lightskyblue:8900346,lightslategray:7833753,lightslategrey:7833753,lightsteelblue:11584734,lightyellow:16777184,lime:65280,limegreen:3329330,linen:16445670,magenta:16711935,maroon:8388608,mediumaquamarine:6737322,mediumblue:205,mediumorchid:12211667,mediumpurple:9662683,mediumseagreen:3978097,mediumslateblue:8087790,mediumspringgreen:64154,mediumturquoise:4772300,mediumvioletred:13047173,midnightblue:1644912,mintcream:16121850,mistyrose:16770273,moccasin:16770229,navajowhite:16768685,navy:128,oldlace:16643558,olive:8421376,olivedrab:7048739,orange:16753920,orangered:16729344,orchid:14315734,palegoldenrod:15657130,palegreen:10025880,paleturquoise:11529966,palevioletred:14381203,papayawhip:16773077,peachpuff:16767673,peru:13468991,pink:16761035,plum:14524637,powderblue:11591910,purple:8388736,rebeccapurple:6697881,red:16711680,rosybrown:12357519,royalblue:4286945,saddlebrown:9127187,salmon:16416882,sandybrown:16032864,seagreen:3050327,seashell:16774638,sienna:10506797,silver:12632256,skyblue:8900331,slateblue:6970061,slategray:7372944,slategrey:7372944,snow:16775930,springgreen:65407,steelblue:4620980,tan:13808780,teal:32896,thistle:14204888,tomato:16737095,turquoise:4251856,violet:15631086,wheat:16113331,white:16777215,whitesmoke:16119285,yellow:16776960,yellowgreen:10145074},Cs={h:0,s:0,l:0},Ma={h:0,s:0,l:0};function sl(i,t,e){return e<0&&(e+=1),e>1&&(e-=1),e<1/6?i+(t-i)*6*e:e<1/2?t:e<2/3?i+(t-i)*6*(2/3-e):i}class zt{constructor(t,e,n){return this.isColor=!0,this.r=1,this.g=1,this.b=1,this.set(t,e,n)}set(t,e,n){if(e===void 0&&n===void 0){const s=t;s&&s.isColor?this.copy(s):typeof s=="number"?this.setHex(s):typeof s=="string"&&this.setStyle(s)}else this.setRGB(t,e,n);return this}setScalar(t){return this.r=t,this.g=t,this.b=t,this}setHex(t,e=Ai){return t=Math.floor(t),this.r=(t>>16&255)/255,this.g=(t>>8&255)/255,this.b=(t&255)/255,fe.toWorkingColorSpace(this,e),this}setRGB(t,e,n,s=fe.workingColorSpace){return this.r=t,this.g=e,this.b=n,fe.toWorkingColorSpace(this,s),this}setHSL(t,e,n,s=fe.workingColorSpace){if(t=pu(t,1),e=ae(e,0,1),n=ae(n,0,1),e===0)this.r=this.g=this.b=n;else{const o=n<=.5?n*(1+e):n+e-n*e,a=2*n-o;this.r=sl(a,o,t+1/3),this.g=sl(a,o,t),this.b=sl(a,o,t-1/3)}return fe.toWorkingColorSpace(this,s),this}setStyle(t,e=Ai){function n(o){o!==void 0&&parseFloat(o)<1&&console.warn("THREE.Color: Alpha component of "+t+" will be ignored.")}let s;if(s=/^(\w+)\(([^\)]*)\)/.exec(t)){let o;const a=s[1],r=s[2];switch(a){case"rgb":case"rgba":if(o=/^\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*(\d*\.?\d+)\s*)?$/.exec(r))return n(o[4]),this.setRGB(Math.min(255,parseInt(o[1],10))/255,Math.min(255,parseInt(o[2],10))/255,Math.min(255,parseInt(o[3],10))/255,e);if(o=/^\s*(\d+)\%\s*,\s*(\d+)\%\s*,\s*(\d+)\%\s*(?:,\s*(\d*\.?\d+)\s*)?$/.exec(r))return n(o[4]),this.setRGB(Math.min(100,parseInt(o[1],10))/100,Math.min(100,parseInt(o[2],10))/100,Math.min(100,parseInt(o[3],10))/100,e);break;case"hsl":case"hsla":if(o=/^\s*(\d*\.?\d+)\s*,\s*(\d*\.?\d+)\%\s*,\s*(\d*\.?\d+)\%\s*(?:,\s*(\d*\.?\d+)\s*)?$/.exec(r))return n(o[4]),this.setHSL(parseFloat(o[1])/360,parseFloat(o[2])/100,parseFloat(o[3])/100,e);break;default:console.warn("THREE.Color: Unknown color model "+t)}}else if(s=/^\#([A-Fa-f\d]+)$/.exec(t)){const o=s[1],a=o.length;if(a===3)return this.setRGB(parseInt(o.charAt(0),16)/15,parseInt(o.charAt(1),16)/15,parseInt(o.charAt(2),16)/15,e);if(a===6)return this.setHex(parseInt(o,16),e);console.warn("THREE.Color: Invalid hex color "+t)}else if(t&&t.length>0)return this.setColorName(t,e);return this}setColorName(t,e=Ai){const n=qh[t.toLowerCase()];return n!==void 0?this.setHex(n,e):console.warn("THREE.Color: Unknown color "+t),this}clone(){return new this.constructor(this.r,this.g,this.b)}copy(t){return this.r=t.r,this.g=t.g,this.b=t.b,this}copySRGBToLinear(t){return this.r=Ss(t.r),this.g=Ss(t.g),this.b=Ss(t.b),this}copyLinearToSRGB(t){return this.r=ir(t.r),this.g=ir(t.g),this.b=ir(t.b),this}convertSRGBToLinear(){return this.copySRGBToLinear(this),this}convertLinearToSRGB(){return this.copyLinearToSRGB(this),this}getHex(t=Ai){return fe.fromWorkingColorSpace(yn.copy(this),t),Math.round(ae(yn.r*255,0,255))*65536+Math.round(ae(yn.g*255,0,255))*256+Math.round(ae(yn.b*255,0,255))}getHexString(t=Ai){return("000000"+this.getHex(t).toString(16)).slice(-6)}getHSL(t,e=fe.workingColorSpace){fe.fromWorkingColorSpace(yn.copy(this),e);const n=yn.r,s=yn.g,o=yn.b,a=Math.max(n,s,o),r=Math.min(n,s,o);let c,l;const u=(r+a)/2;if(r===a)c=0,l=0;else{const d=a-r;switch(l=u<=.5?d/(a+r):d/(2-a-r),a){case n:c=(s-o)/d+(s<o?6:0);break;case s:c=(o-n)/d+2;break;case o:c=(n-s)/d+4;break}c/=6}return t.h=c,t.s=l,t.l=u,t}getRGB(t,e=fe.workingColorSpace){return fe.fromWorkingColorSpace(yn.copy(this),e),t.r=yn.r,t.g=yn.g,t.b=yn.b,t}getStyle(t=Ai){fe.fromWorkingColorSpace(yn.copy(this),t);const e=yn.r,n=yn.g,s=yn.b;return t!==Ai?`color(${t} ${e.toFixed(3)} ${n.toFixed(3)} ${s.toFixed(3)})`:`rgb(${Math.round(e*255)},${Math.round(n*255)},${Math.round(s*255)})`}offsetHSL(t,e,n){return this.getHSL(Cs),this.setHSL(Cs.h+t,Cs.s+e,Cs.l+n)}add(t){return this.r+=t.r,this.g+=t.g,this.b+=t.b,this}addColors(t,e){return this.r=t.r+e.r,this.g=t.g+e.g,this.b=t.b+e.b,this}addScalar(t){return this.r+=t,this.g+=t,this.b+=t,this}sub(t){return this.r=Math.max(0,this.r-t.r),this.g=Math.max(0,this.g-t.g),this.b=Math.max(0,this.b-t.b),this}multiply(t){return this.r*=t.r,this.g*=t.g,this.b*=t.b,this}multiplyScalar(t){return this.r*=t,this.g*=t,this.b*=t,this}lerp(t,e){return this.r+=(t.r-this.r)*e,this.g+=(t.g-this.g)*e,this.b+=(t.b-this.b)*e,this}lerpColors(t,e,n){return this.r=t.r+(e.r-t.r)*n,this.g=t.g+(e.g-t.g)*n,this.b=t.b+(e.b-t.b)*n,this}lerpHSL(t,e){this.getHSL(Cs),t.getHSL(Ma);const n=$r(Cs.h,Ma.h,e),s=$r(Cs.s,Ma.s,e),o=$r(Cs.l,Ma.l,e);return this.setHSL(n,s,o),this}setFromVector3(t){return this.r=t.x,this.g=t.y,this.b=t.z,this}applyMatrix3(t){const e=this.r,n=this.g,s=this.b,o=t.elements;return this.r=o[0]*e+o[3]*n+o[6]*s,this.g=o[1]*e+o[4]*n+o[7]*s,this.b=o[2]*e+o[5]*n+o[8]*s,this}equals(t){return t.r===this.r&&t.g===this.g&&t.b===this.b}fromArray(t,e=0){return this.r=t[e],this.g=t[e+1],this.b=t[e+2],this}toArray(t=[],e=0){return t[e]=this.r,t[e+1]=this.g,t[e+2]=this.b,t}fromBufferAttribute(t,e){return this.r=t.getX(e),this.g=t.getY(e),this.b=t.getZ(e),this}toJSON(){return this.getHex()}*[Symbol.iterator](){yield this.r,yield this.g,yield this.b}}const yn=new zt;zt.NAMES=qh;let M0=0;class Ts extends mr{constructor(){super(),this.isMaterial=!0,Object.defineProperty(this,"id",{value:M0++}),this.uuid=Ms(),this.name="",this.type="Material",this.blending=1,this.side=0,this.vertexColors=!1,this.opacity=1,this.transparent=!1,this.alphaHash=!1,this.blendSrc=204,this.blendDst=205,this.blendEquation=100,this.blendSrcAlpha=null,this.blendDstAlpha=null,this.blendEquationAlpha=null,this.blendColor=new zt(0,0,0),this.blendAlpha=0,this.depthFunc=3,this.depthTest=!0,this.depthWrite=!0,this.stencilWriteMask=255,this.stencilFunc=519,this.stencilRef=0,this.stencilFuncMask=255,this.stencilFail=7680,this.stencilZFail=7680,this.stencilZPass=7680,this.stencilWrite=!1,this.clippingPlanes=null,this.clipIntersection=!1,this.clipShadows=!1,this.shadowSide=null,this.colorWrite=!0,this.precision=null,this.polygonOffset=!1,this.polygonOffsetFactor=0,this.polygonOffsetUnits=0,this.dithering=!1,this.alphaToCoverage=!1,this.premultipliedAlpha=!1,this.forceSinglePass=!1,this.visible=!0,this.toneMapped=!0,this.userData={},this.version=0,this._alphaTest=0}get alphaTest(){return this._alphaTest}set alphaTest(t){this._alphaTest>0!=t>0&&this.version++,this._alphaTest=t}onBeforeRender(){}onBeforeCompile(){}customProgramCacheKey(){return this.onBeforeCompile.toString()}setValues(t){if(t!==void 0)for(const e in t){const n=t[e];if(n===void 0){console.warn(`THREE.Material: parameter '${e}' has value of undefined.`);continue}const s=this[e];if(s===void 0){console.warn(`THREE.Material: '${e}' is not a property of THREE.${this.type}.`);continue}s&&s.isColor?s.set(n):s&&s.isVector3&&n&&n.isVector3?s.copy(n):this[e]=n}}toJSON(t){const e=t===void 0||typeof t=="string";e&&(t={textures:{},images:{}});const n={metadata:{version:4.6,type:"Material",generator:"Material.toJSON"}};n.uuid=this.uuid,n.type=this.type,this.name!==""&&(n.name=this.name),this.color&&this.color.isColor&&(n.color=this.color.getHex()),this.roughness!==void 0&&(n.roughness=this.roughness),this.metalness!==void 0&&(n.metalness=this.metalness),this.sheen!==void 0&&(n.sheen=this.sheen),this.sheenColor&&this.sheenColor.isColor&&(n.sheenColor=this.sheenColor.getHex()),this.sheenRoughness!==void 0&&(n.sheenRoughness=this.sheenRoughness),this.emissive&&this.emissive.isColor&&(n.emissive=this.emissive.getHex()),this.emissiveIntensity!==void 0&&this.emissiveIntensity!==1&&(n.emissiveIntensity=this.emissiveIntensity),this.specular&&this.specular.isColor&&(n.specular=this.specular.getHex()),this.specularIntensity!==void 0&&(n.specularIntensity=this.specularIntensity),this.specularColor&&this.specularColor.isColor&&(n.specularColor=this.specularColor.getHex()),this.shininess!==void 0&&(n.shininess=this.shininess),this.clearcoat!==void 0&&(n.clearcoat=this.clearcoat),this.clearcoatRoughness!==void 0&&(n.clearcoatRoughness=this.clearcoatRoughness),this.clearcoatMap&&this.clearcoatMap.isTexture&&(n.clearcoatMap=this.clearcoatMap.toJSON(t).uuid),this.clearcoatRoughnessMap&&this.clearcoatRoughnessMap.isTexture&&(n.clearcoatRoughnessMap=this.clearcoatRoughnessMap.toJSON(t).uuid),this.clearcoatNormalMap&&this.clearcoatNormalMap.isTexture&&(n.clearcoatNormalMap=this.clearcoatNormalMap.toJSON(t).uuid,n.clearcoatNormalScale=this.clearcoatNormalScale.toArray()),this.dispersion!==void 0&&(n.dispersion=this.dispersion),this.iridescence!==void 0&&(n.iridescence=this.iridescence),this.iridescenceIOR!==void 0&&(n.iridescenceIOR=this.iridescenceIOR),this.iridescenceThicknessRange!==void 0&&(n.iridescenceThicknessRange=this.iridescenceThicknessRange),this.iridescenceMap&&this.iridescenceMap.isTexture&&(n.iridescenceMap=this.iridescenceMap.toJSON(t).uuid),this.iridescenceThicknessMap&&this.iridescenceThicknessMap.isTexture&&(n.iridescenceThicknessMap=this.iridescenceThicknessMap.toJSON(t).uuid),this.anisotropy!==void 0&&(n.anisotropy=this.anisotropy),this.anisotropyRotation!==void 0&&(n.anisotropyRotation=this.anisotropyRotation),this.anisotropyMap&&this.anisotropyMap.isTexture&&(n.anisotropyMap=this.anisotropyMap.toJSON(t).uuid),this.map&&this.map.isTexture&&(n.map=this.map.toJSON(t).uuid),this.matcap&&this.matcap.isTexture&&(n.matcap=this.matcap.toJSON(t).uuid),this.alphaMap&&this.alphaMap.isTexture&&(n.alphaMap=this.alphaMap.toJSON(t).uuid),this.lightMap&&this.lightMap.isTexture&&(n.lightMap=this.lightMap.toJSON(t).uuid,n.lightMapIntensity=this.lightMapIntensity),this.aoMap&&this.aoMap.isTexture&&(n.aoMap=this.aoMap.toJSON(t).uuid,n.aoMapIntensity=this.aoMapIntensity),this.bumpMap&&this.bumpMap.isTexture&&(n.bumpMap=this.bumpMap.toJSON(t).uuid,n.bumpScale=this.bumpScale),this.normalMap&&this.normalMap.isTexture&&(n.normalMap=this.normalMap.toJSON(t).uuid,n.normalMapType=this.normalMapType,n.normalScale=this.normalScale.toArray()),this.displacementMap&&this.displacementMap.isTexture&&(n.displacementMap=this.displacementMap.toJSON(t).uuid,n.displacementScale=this.displacementScale,n.displacementBias=this.displacementBias),this.roughnessMap&&this.roughnessMap.isTexture&&(n.roughnessMap=this.roughnessMap.toJSON(t).uuid),this.metalnessMap&&this.metalnessMap.isTexture&&(n.metalnessMap=this.metalnessMap.toJSON(t).uuid),this.emissiveMap&&this.emissiveMap.isTexture&&(n.emissiveMap=this.emissiveMap.toJSON(t).uuid),this.specularMap&&this.specularMap.isTexture&&(n.specularMap=this.specularMap.toJSON(t).uuid),this.specularIntensityMap&&this.specularIntensityMap.isTexture&&(n.specularIntensityMap=this.specularIntensityMap.toJSON(t).uuid),this.specularColorMap&&this.specularColorMap.isTexture&&(n.specularColorMap=this.specularColorMap.toJSON(t).uuid),this.envMap&&this.envMap.isTexture&&(n.envMap=this.envMap.toJSON(t).uuid,this.combine!==void 0&&(n.combine=this.combine)),this.envMapRotation!==void 0&&(n.envMapRotation=this.envMapRotation.toArray()),this.envMapIntensity!==void 0&&(n.envMapIntensity=this.envMapIntensity),this.reflectivity!==void 0&&(n.reflectivity=this.reflectivity),this.refractionRatio!==void 0&&(n.refractionRatio=this.refractionRatio),this.gradientMap&&this.gradientMap.isTexture&&(n.gradientMap=this.gradientMap.toJSON(t).uuid),this.transmission!==void 0&&(n.transmission=this.transmission),this.transmissionMap&&this.transmissionMap.isTexture&&(n.transmissionMap=this.transmissionMap.toJSON(t).uuid),this.thickness!==void 0&&(n.thickness=this.thickness),this.thicknessMap&&this.thicknessMap.isTexture&&(n.thicknessMap=this.thicknessMap.toJSON(t).uuid),this.attenuationDistance!==void 0&&this.attenuationDistance!==1/0&&(n.attenuationDistance=this.attenuationDistance),this.attenuationColor!==void 0&&(n.attenuationColor=this.attenuationColor.getHex()),this.size!==void 0&&(n.size=this.size),this.shadowSide!==null&&(n.shadowSide=this.shadowSide),this.sizeAttenuation!==void 0&&(n.sizeAttenuation=this.sizeAttenuation),this.blending!==1&&(n.blending=this.blending),this.side!==0&&(n.side=this.side),this.vertexColors===!0&&(n.vertexColors=!0),this.opacity<1&&(n.opacity=this.opacity),this.transparent===!0&&(n.transparent=!0),this.blendSrc!==204&&(n.blendSrc=this.blendSrc),this.blendDst!==205&&(n.blendDst=this.blendDst),this.blendEquation!==100&&(n.blendEquation=this.blendEquation),this.blendSrcAlpha!==null&&(n.blendSrcAlpha=this.blendSrcAlpha),this.blendDstAlpha!==null&&(n.blendDstAlpha=this.blendDstAlpha),this.blendEquationAlpha!==null&&(n.blendEquationAlpha=this.blendEquationAlpha),this.blendColor&&this.blendColor.isColor&&(n.blendColor=this.blendColor.getHex()),this.blendAlpha!==0&&(n.blendAlpha=this.blendAlpha),this.depthFunc!==3&&(n.depthFunc=this.depthFunc),this.depthTest===!1&&(n.depthTest=this.depthTest),this.depthWrite===!1&&(n.depthWrite=this.depthWrite),this.colorWrite===!1&&(n.colorWrite=this.colorWrite),this.stencilWriteMask!==255&&(n.stencilWriteMask=this.stencilWriteMask),this.stencilFunc!==519&&(n.stencilFunc=this.stencilFunc),this.stencilRef!==0&&(n.stencilRef=this.stencilRef),this.stencilFuncMask!==255&&(n.stencilFuncMask=this.stencilFuncMask),this.stencilFail!==7680&&(n.stencilFail=this.stencilFail),this.stencilZFail!==7680&&(n.stencilZFail=this.stencilZFail),this.stencilZPass!==7680&&(n.stencilZPass=this.stencilZPass),this.stencilWrite===!0&&(n.stencilWrite=this.stencilWrite),this.rotation!==void 0&&this.rotation!==0&&(n.rotation=this.rotation),this.polygonOffset===!0&&(n.polygonOffset=!0),this.polygonOffsetFactor!==0&&(n.polygonOffsetFactor=this.polygonOffsetFactor),this.polygonOffsetUnits!==0&&(n.polygonOffsetUnits=this.polygonOffsetUnits),this.linewidth!==void 0&&this.linewidth!==1&&(n.linewidth=this.linewidth),this.dashSize!==void 0&&(n.dashSize=this.dashSize),this.gapSize!==void 0&&(n.gapSize=this.gapSize),this.scale!==void 0&&(n.scale=this.scale),this.dithering===!0&&(n.dithering=!0),this.alphaTest>0&&(n.alphaTest=this.alphaTest),this.alphaHash===!0&&(n.alphaHash=!0),this.alphaToCoverage===!0&&(n.alphaToCoverage=!0),this.premultipliedAlpha===!0&&(n.premultipliedAlpha=!0),this.forceSinglePass===!0&&(n.forceSinglePass=!0),this.wireframe===!0&&(n.wireframe=!0),this.wireframeLinewidth>1&&(n.wireframeLinewidth=this.wireframeLinewidth),this.wireframeLinecap!=="round"&&(n.wireframeLinecap=this.wireframeLinecap),this.wireframeLinejoin!=="round"&&(n.wireframeLinejoin=this.wireframeLinejoin),this.flatShading===!0&&(n.flatShading=!0),this.visible===!1&&(n.visible=!1),this.toneMapped===!1&&(n.toneMapped=!1),this.fog===!1&&(n.fog=!1),Object.keys(this.userData).length>0&&(n.userData=this.userData);function s(o){const a=[];for(const r in o){const c=o[r];delete c.metadata,a.push(c)}return a}if(e){const o=s(t.textures),a=s(t.images);o.length>0&&(n.textures=o),a.length>0&&(n.images=a)}return n}clone(){return new this.constructor().copy(this)}copy(t){this.name=t.name,this.blending=t.blending,this.side=t.side,this.vertexColors=t.vertexColors,this.opacity=t.opacity,this.transparent=t.transparent,this.blendSrc=t.blendSrc,this.blendDst=t.blendDst,this.blendEquation=t.blendEquation,this.blendSrcAlpha=t.blendSrcAlpha,this.blendDstAlpha=t.blendDstAlpha,this.blendEquationAlpha=t.blendEquationAlpha,this.blendColor.copy(t.blendColor),this.blendAlpha=t.blendAlpha,this.depthFunc=t.depthFunc,this.depthTest=t.depthTest,this.depthWrite=t.depthWrite,this.stencilWriteMask=t.stencilWriteMask,this.stencilFunc=t.stencilFunc,this.stencilRef=t.stencilRef,this.stencilFuncMask=t.stencilFuncMask,this.stencilFail=t.stencilFail,this.stencilZFail=t.stencilZFail,this.stencilZPass=t.stencilZPass,this.stencilWrite=t.stencilWrite;const e=t.clippingPlanes;let n=null;if(e!==null){const s=e.length;n=new Array(s);for(let o=0;o!==s;++o)n[o]=e[o].clone()}return this.clippingPlanes=n,this.clipIntersection=t.clipIntersection,this.clipShadows=t.clipShadows,this.shadowSide=t.shadowSide,this.colorWrite=t.colorWrite,this.precision=t.precision,this.polygonOffset=t.polygonOffset,this.polygonOffsetFactor=t.polygonOffsetFactor,this.polygonOffsetUnits=t.polygonOffsetUnits,this.dithering=t.dithering,this.alphaTest=t.alphaTest,this.alphaHash=t.alphaHash,this.alphaToCoverage=t.alphaToCoverage,this.premultipliedAlpha=t.premultipliedAlpha,this.forceSinglePass=t.forceSinglePass,this.visible=t.visible,this.toneMapped=t.toneMapped,this.userData=JSON.parse(JSON.stringify(t.userData)),this}dispose(){this.dispatchEvent({type:"dispose"})}set needsUpdate(t){t===!0&&this.version++}onBuild(){console.warn("Material: onBuild() has been removed.")}}class gu extends Ts{constructor(t){super(),this.isMeshBasicMaterial=!0,this.type="MeshBasicMaterial",this.color=new zt(16777215),this.map=null,this.lightMap=null,this.lightMapIntensity=1,this.aoMap=null,this.aoMapIntensity=1,this.specularMap=null,this.alphaMap=null,this.envMap=null,this.envMapRotation=new en,this.combine=0,this.reflectivity=1,this.refractionRatio=.98,this.wireframe=!1,this.wireframeLinewidth=1,this.wireframeLinecap="round",this.wireframeLinejoin="round",this.fog=!0,this.setValues(t)}copy(t){return super.copy(t),this.color.copy(t.color),this.map=t.map,this.lightMap=t.lightMap,this.lightMapIntensity=t.lightMapIntensity,this.aoMap=t.aoMap,this.aoMapIntensity=t.aoMapIntensity,this.specularMap=t.specularMap,this.alphaMap=t.alphaMap,this.envMap=t.envMap,this.envMapRotation.copy(t.envMapRotation),this.combine=t.combine,this.reflectivity=t.reflectivity,this.refractionRatio=t.refractionRatio,this.wireframe=t.wireframe,this.wireframeLinewidth=t.wireframeLinewidth,this.wireframeLinecap=t.wireframeLinecap,this.wireframeLinejoin=t.wireframeLinejoin,this.fog=t.fog,this}}const $e=new D,Sa=new bt;class bi{constructor(t,e,n=!1){if(Array.isArray(t))throw new TypeError("THREE.BufferAttribute: array should be a Typed Array.");this.isBufferAttribute=!0,this.name="",this.array=t,this.itemSize=e,this.count=t!==void 0?t.length/e:0,this.normalized=n,this.usage=35044,this.updateRanges=[],this.gpuType=1015,this.version=0}onUploadCallback(){}set needsUpdate(t){t===!0&&this.version++}setUsage(t){return this.usage=t,this}addUpdateRange(t,e){this.updateRanges.push({start:t,count:e})}clearUpdateRanges(){this.updateRanges.length=0}copy(t){return this.name=t.name,this.array=new t.array.constructor(t.array),this.itemSize=t.itemSize,this.count=t.count,this.normalized=t.normalized,this.usage=t.usage,this.gpuType=t.gpuType,this}copyAt(t,e,n){t*=this.itemSize,n*=e.itemSize;for(let s=0,o=this.itemSize;s<o;s++)this.array[t+s]=e.array[n+s];return this}copyArray(t){return this.array.set(t),this}applyMatrix3(t){if(this.itemSize===2)for(let e=0,n=this.count;e<n;e++)Sa.fromBufferAttribute(this,e),Sa.applyMatrix3(t),this.setXY(e,Sa.x,Sa.y);else if(this.itemSize===3)for(let e=0,n=this.count;e<n;e++)$e.fromBufferAttribute(this,e),$e.applyMatrix3(t),this.setXYZ(e,$e.x,$e.y,$e.z);return this}applyMatrix4(t){for(let e=0,n=this.count;e<n;e++)$e.fromBufferAttribute(this,e),$e.applyMatrix4(t),this.setXYZ(e,$e.x,$e.y,$e.z);return this}applyNormalMatrix(t){for(let e=0,n=this.count;e<n;e++)$e.fromBufferAttribute(this,e),$e.applyNormalMatrix(t),this.setXYZ(e,$e.x,$e.y,$e.z);return this}transformDirection(t){for(let e=0,n=this.count;e<n;e++)$e.fromBufferAttribute(this,e),$e.transformDirection(t),this.setXYZ(e,$e.x,$e.y,$e.z);return this}set(t,e=0){return this.array.set(t,e),this}getComponent(t,e){let n=this.array[t*this.itemSize+e];return this.normalized&&(n=Hi(n,this.array)),n}setComponent(t,e,n){return this.normalized&&(n=Ae(n,this.array)),this.array[t*this.itemSize+e]=n,this}getX(t){let e=this.array[t*this.itemSize];return this.normalized&&(e=Hi(e,this.array)),e}setX(t,e){return this.normalized&&(e=Ae(e,this.array)),this.array[t*this.itemSize]=e,this}getY(t){let e=this.array[t*this.itemSize+1];return this.normalized&&(e=Hi(e,this.array)),e}setY(t,e){return this.normalized&&(e=Ae(e,this.array)),this.array[t*this.itemSize+1]=e,this}getZ(t){let e=this.array[t*this.itemSize+2];return this.normalized&&(e=Hi(e,this.array)),e}setZ(t,e){return this.normalized&&(e=Ae(e,this.array)),this.array[t*this.itemSize+2]=e,this}getW(t){let e=this.array[t*this.itemSize+3];return this.normalized&&(e=Hi(e,this.array)),e}setW(t,e){return this.normalized&&(e=Ae(e,this.array)),this.array[t*this.itemSize+3]=e,this}setXY(t,e,n){return t*=this.itemSize,this.normalized&&(e=Ae(e,this.array),n=Ae(n,this.array)),this.array[t+0]=e,this.array[t+1]=n,this}setXYZ(t,e,n,s){return t*=this.itemSize,this.normalized&&(e=Ae(e,this.array),n=Ae(n,this.array),s=Ae(s,this.array)),this.array[t+0]=e,this.array[t+1]=n,this.array[t+2]=s,this}setXYZW(t,e,n,s,o){return t*=this.itemSize,this.normalized&&(e=Ae(e,this.array),n=Ae(n,this.array),s=Ae(s,this.array),o=Ae(o,this.array)),this.array[t+0]=e,this.array[t+1]=n,this.array[t+2]=s,this.array[t+3]=o,this}onUpload(t){return this.onUploadCallback=t,this}clone(){return new this.constructor(this.array,this.itemSize).copy(this)}toJSON(){const t={itemSize:this.itemSize,type:this.array.constructor.name,array:Array.from(this.array),normalized:this.normalized};return this.name!==""&&(t.name=this.name),this.usage!==35044&&(t.usage=this.usage),t}}class $h extends bi{constructor(t,e,n){super(new Uint16Array(t),e,n)}}class Zh extends bi{constructor(t,e,n){super(new Uint32Array(t),e,n)}}class pe extends bi{constructor(t,e,n){super(new Float32Array(t),e,n)}}let S0=0;const fi=new Nt,ol=new ke,bo=new D,Qn=new cn,yr=new cn,hn=new D;class dn extends mr{constructor(){super(),this.isBufferGeometry=!0,Object.defineProperty(this,"id",{value:S0++}),this.uuid=Ms(),this.name="",this.type="BufferGeometry",this.index=null,this.indirect=null,this.attributes={},this.morphAttributes={},this.morphTargetsRelative=!1,this.groups=[],this.boundingBox=null,this.boundingSphere=null,this.drawRange={start:0,count:1/0},this.userData={}}getIndex(){return this.index}setIndex(t){return Array.isArray(t)?this.index=new(Yh(t)?Zh:$h)(t,1):this.index=t,this}setIndirect(t){return this.indirect=t,this}getIndirect(){return this.indirect}getAttribute(t){return this.attributes[t]}setAttribute(t,e){return this.attributes[t]=e,this}deleteAttribute(t){return delete this.attributes[t],this}hasAttribute(t){return this.attributes[t]!==void 0}addGroup(t,e,n=0){this.groups.push({start:t,count:e,materialIndex:n})}clearGroups(){this.groups=[]}setDrawRange(t,e){this.drawRange.start=t,this.drawRange.count=e}applyMatrix4(t){const e=this.attributes.position;e!==void 0&&(e.applyMatrix4(t),e.needsUpdate=!0);const n=this.attributes.normal;if(n!==void 0){const o=new ie().getNormalMatrix(t);n.applyNormalMatrix(o),n.needsUpdate=!0}const s=this.attributes.tangent;return s!==void 0&&(s.transformDirection(t),s.needsUpdate=!0),this.boundingBox!==null&&this.computeBoundingBox(),this.boundingSphere!==null&&this.computeBoundingSphere(),this}applyQuaternion(t){return fi.makeRotationFromQuaternion(t),this.applyMatrix4(fi),this}rotateX(t){return fi.makeRotationX(t),this.applyMatrix4(fi),this}rotateY(t){return fi.makeRotationY(t),this.applyMatrix4(fi),this}rotateZ(t){return fi.makeRotationZ(t),this.applyMatrix4(fi),this}translate(t,e,n){return fi.makeTranslation(t,e,n),this.applyMatrix4(fi),this}scale(t,e,n){return fi.makeScale(t,e,n),this.applyMatrix4(fi),this}lookAt(t){return ol.lookAt(t),ol.updateMatrix(),this.applyMatrix4(ol.matrix),this}center(){return this.computeBoundingBox(),this.boundingBox.getCenter(bo).negate(),this.translate(bo.x,bo.y,bo.z),this}setFromPoints(t){const e=this.getAttribute("position");if(e===void 0){const n=[];for(let s=0,o=t.length;s<o;s++){const a=t[s];n.push(a.x,a.y,a.z||0)}this.setAttribute("position",new pe(n,3))}else{const n=Math.min(t.length,e.count);for(let s=0;s<n;s++){const o=t[s];e.setXYZ(s,o.x,o.y,o.z||0)}t.length>e.count&&console.warn("THREE.BufferGeometry: Buffer size too small for points data. Use .dispose() and create a new geometry."),e.needsUpdate=!0}return this}computeBoundingBox(){this.boundingBox===null&&(this.boundingBox=new cn);const t=this.attributes.position,e=this.morphAttributes.position;if(t&&t.isGLBufferAttribute){console.error("THREE.BufferGeometry.computeBoundingBox(): GLBufferAttribute requires a manual bounding box.",this),this.boundingBox.set(new D(-1/0,-1/0,-1/0),new D(1/0,1/0,1/0));return}if(t!==void 0){if(this.boundingBox.setFromBufferAttribute(t),e)for(let n=0,s=e.length;n<s;n++){const o=e[n];Qn.setFromBufferAttribute(o),this.morphTargetsRelative?(hn.addVectors(this.boundingBox.min,Qn.min),this.boundingBox.expandByPoint(hn),hn.addVectors(this.boundingBox.max,Qn.max),this.boundingBox.expandByPoint(hn)):(this.boundingBox.expandByPoint(Qn.min),this.boundingBox.expandByPoint(Qn.max))}}else this.boundingBox.makeEmpty();(isNaN(this.boundingBox.min.x)||isNaN(this.boundingBox.min.y)||isNaN(this.boundingBox.min.z))&&console.error('THREE.BufferGeometry.computeBoundingBox(): Computed min/max have NaN values. The "position" attribute is likely to have NaN values.',this)}computeBoundingSphere(){this.boundingSphere===null&&(this.boundingSphere=new Ci);const t=this.attributes.position,e=this.morphAttributes.position;if(t&&t.isGLBufferAttribute){console.error("THREE.BufferGeometry.computeBoundingSphere(): GLBufferAttribute requires a manual bounding sphere.",this),this.boundingSphere.set(new D,1/0);return}if(t){const n=this.boundingSphere.center;if(Qn.setFromBufferAttribute(t),e)for(let o=0,a=e.length;o<a;o++){const r=e[o];yr.setFromBufferAttribute(r),this.morphTargetsRelative?(hn.addVectors(Qn.min,yr.min),Qn.expandByPoint(hn),hn.addVectors(Qn.max,yr.max),Qn.expandByPoint(hn)):(Qn.expandByPoint(yr.min),Qn.expandByPoint(yr.max))}Qn.getCenter(n);let s=0;for(let o=0,a=t.count;o<a;o++)hn.fromBufferAttribute(t,o),s=Math.max(s,n.distanceToSquared(hn));if(e)for(let o=0,a=e.length;o<a;o++){const r=e[o],c=this.morphTargetsRelative;for(let l=0,u=r.count;l<u;l++)hn.fromBufferAttribute(r,l),c&&(bo.fromBufferAttribute(t,l),hn.add(bo)),s=Math.max(s,n.distanceToSquared(hn))}this.boundingSphere.radius=Math.sqrt(s),isNaN(this.boundingSphere.radius)&&console.error('THREE.BufferGeometry.computeBoundingSphere(): Computed radius is NaN. The "position" attribute is likely to have NaN values.',this)}}computeTangents(){const t=this.index,e=this.attributes;if(t===null||e.position===void 0||e.normal===void 0||e.uv===void 0){console.error("THREE.BufferGeometry: .computeTangents() failed. Missing required attributes (index, position, normal or uv)");return}const n=e.position,s=e.normal,o=e.uv;this.hasAttribute("tangent")===!1&&this.setAttribute("tangent",new bi(new Float32Array(4*n.count),4));const a=this.getAttribute("tangent"),r=[],c=[];for(let w=0;w<n.count;w++)r[w]=new D,c[w]=new D;const l=new D,u=new D,d=new D,f=new bt,h=new bt,p=new bt,_=new D,m=new D;function g(w,T,A){l.fromBufferAttribute(n,w),u.fromBufferAttribute(n,T),d.fromBufferAttribute(n,A),f.fromBufferAttribute(o,w),h.fromBufferAttribute(o,T),p.fromBufferAttribute(o,A),u.sub(l),d.sub(l),h.sub(f),p.sub(f);const b=1/(h.x*p.y-p.x*h.y);isFinite(b)&&(_.copy(u).multiplyScalar(p.y).addScaledVector(d,-h.y).multiplyScalar(b),m.copy(d).multiplyScalar(h.x).addScaledVector(u,-p.x).multiplyScalar(b),r[w].add(_),r[T].add(_),r[A].add(_),c[w].add(m),c[T].add(m),c[A].add(m))}let S=this.groups;S.length===0&&(S=[{start:0,count:t.count}]);for(let w=0,T=S.length;w<T;++w){const A=S[w],b=A.start,E=A.count;for(let y=b,v=b+E;y<v;y+=3)g(t.getX(y+0),t.getX(y+1),t.getX(y+2))}const x=new D,M=new D,I=new D,P=new D;function U(w){I.fromBufferAttribute(s,w),P.copy(I);const T=r[w];x.copy(T),x.sub(I.multiplyScalar(I.dot(T))).normalize(),M.crossVectors(P,T);const b=M.dot(c[w])<0?-1:1;a.setXYZW(w,x.x,x.y,x.z,b)}for(let w=0,T=S.length;w<T;++w){const A=S[w],b=A.start,E=A.count;for(let y=b,v=b+E;y<v;y+=3)U(t.getX(y+0)),U(t.getX(y+1)),U(t.getX(y+2))}}computeVertexNormals(){const t=this.index,e=this.getAttribute("position");if(e!==void 0){let n=this.getAttribute("normal");if(n===void 0)n=new bi(new Float32Array(e.count*3),3),this.setAttribute("normal",n);else for(let f=0,h=n.count;f<h;f++)n.setXYZ(f,0,0,0);const s=new D,o=new D,a=new D,r=new D,c=new D,l=new D,u=new D,d=new D;if(t)for(let f=0,h=t.count;f<h;f+=3){const p=t.getX(f+0),_=t.getX(f+1),m=t.getX(f+2);s.fromBufferAttribute(e,p),o.fromBufferAttribute(e,_),a.fromBufferAttribute(e,m),u.subVectors(a,o),d.subVectors(s,o),u.cross(d),r.fromBufferAttribute(n,p),c.fromBufferAttribute(n,_),l.fromBufferAttribute(n,m),r.add(u),c.add(u),l.add(u),n.setXYZ(p,r.x,r.y,r.z),n.setXYZ(_,c.x,c.y,c.z),n.setXYZ(m,l.x,l.y,l.z)}else for(let f=0,h=e.count;f<h;f+=3)s.fromBufferAttribute(e,f+0),o.fromBufferAttribute(e,f+1),a.fromBufferAttribute(e,f+2),u.subVectors(a,o),d.subVectors(s,o),u.cross(d),n.setXYZ(f+0,u.x,u.y,u.z),n.setXYZ(f+1,u.x,u.y,u.z),n.setXYZ(f+2,u.x,u.y,u.z);this.normalizeNormals(),n.needsUpdate=!0}}normalizeNormals(){const t=this.attributes.normal;for(let e=0,n=t.count;e<n;e++)hn.fromBufferAttribute(t,e),hn.normalize(),t.setXYZ(e,hn.x,hn.y,hn.z)}toNonIndexed(){function t(r,c){const l=r.array,u=r.itemSize,d=r.normalized,f=new l.constructor(c.length*u);let h=0,p=0;for(let _=0,m=c.length;_<m;_++){r.isInterleavedBufferAttribute?h=c[_]*r.data.stride+r.offset:h=c[_]*u;for(let g=0;g<u;g++)f[p++]=l[h++]}return new bi(f,u,d)}if(this.index===null)return console.warn("THREE.BufferGeometry.toNonIndexed(): BufferGeometry is already non-indexed."),this;const e=new dn,n=this.index.array,s=this.attributes;for(const r in s){const c=s[r],l=t(c,n);e.setAttribute(r,l)}const o=this.morphAttributes;for(const r in o){const c=[],l=o[r];for(let u=0,d=l.length;u<d;u++){const f=l[u],h=t(f,n);c.push(h)}e.morphAttributes[r]=c}e.morphTargetsRelative=this.morphTargetsRelative;const a=this.groups;for(let r=0,c=a.length;r<c;r++){const l=a[r];e.addGroup(l.start,l.count,l.materialIndex)}return e}toJSON(){const t={metadata:{version:4.6,type:"BufferGeometry",generator:"BufferGeometry.toJSON"}};if(t.uuid=this.uuid,t.type=this.type,this.name!==""&&(t.name=this.name),Object.keys(this.userData).length>0&&(t.userData=this.userData),this.parameters!==void 0){const c=this.parameters;for(const l in c)c[l]!==void 0&&(t[l]=c[l]);return t}t.data={attributes:{}};const e=this.index;e!==null&&(t.data.index={type:e.array.constructor.name,array:Array.prototype.slice.call(e.array)});const n=this.attributes;for(const c in n){const l=n[c];t.data.attributes[c]=l.toJSON(t.data)}const s={};let o=!1;for(const c in this.morphAttributes){const l=this.morphAttributes[c],u=[];for(let d=0,f=l.length;d<f;d++){const h=l[d];u.push(h.toJSON(t.data))}u.length>0&&(s[c]=u,o=!0)}o&&(t.data.morphAttributes=s,t.data.morphTargetsRelative=this.morphTargetsRelative);const a=this.groups;a.length>0&&(t.data.groups=JSON.parse(JSON.stringify(a)));const r=this.boundingSphere;return r!==null&&(t.data.boundingSphere={center:r.center.toArray(),radius:r.radius}),t}clone(){return new this.constructor().copy(this)}copy(t){this.index=null,this.attributes={},this.morphAttributes={},this.groups=[],this.boundingBox=null,this.boundingSphere=null;const e={};this.name=t.name;const n=t.index;n!==null&&this.setIndex(n.clone(e));const s=t.attributes;for(const l in s){const u=s[l];this.setAttribute(l,u.clone(e))}const o=t.morphAttributes;for(const l in o){const u=[],d=o[l];for(let f=0,h=d.length;f<h;f++)u.push(d[f].clone(e));this.morphAttributes[l]=u}this.morphTargetsRelative=t.morphTargetsRelative;const a=t.groups;for(let l=0,u=a.length;l<u;l++){const d=a[l];this.addGroup(d.start,d.count,d.materialIndex)}const r=t.boundingBox;r!==null&&(this.boundingBox=r.clone());const c=t.boundingSphere;return c!==null&&(this.boundingSphere=c.clone()),this.drawRange.start=t.drawRange.start,this.drawRange.count=t.drawRange.count,this.userData=t.userData,this}dispose(){this.dispatchEvent({type:"dispose"})}}const td=new Nt,$s=new Dc,ya=new Ci,ed=new D,Ta=new D,Ea=new D,Aa=new D,rl=new D,Ra=new D,nd=new D,ba=new D;class ve extends ke{constructor(t=new dn,e=new gu){super(),this.isMesh=!0,this.type="Mesh",this.geometry=t,this.material=e,this.updateMorphTargets()}copy(t,e){return super.copy(t,e),t.morphTargetInfluences!==void 0&&(this.morphTargetInfluences=t.morphTargetInfluences.slice()),t.morphTargetDictionary!==void 0&&(this.morphTargetDictionary=Object.assign({},t.morphTargetDictionary)),this.material=Array.isArray(t.material)?t.material.slice():t.material,this.geometry=t.geometry,this}updateMorphTargets(){const e=this.geometry.morphAttributes,n=Object.keys(e);if(n.length>0){const s=e[n[0]];if(s!==void 0){this.morphTargetInfluences=[],this.morphTargetDictionary={};for(let o=0,a=s.length;o<a;o++){const r=s[o].name||String(o);this.morphTargetInfluences.push(0),this.morphTargetDictionary[r]=o}}}}getVertexPosition(t,e){const n=this.geometry,s=n.attributes.position,o=n.morphAttributes.position,a=n.morphTargetsRelative;e.fromBufferAttribute(s,t);const r=this.morphTargetInfluences;if(o&&r){Ra.set(0,0,0);for(let c=0,l=o.length;c<l;c++){const u=r[c],d=o[c];u!==0&&(rl.fromBufferAttribute(d,t),a?Ra.addScaledVector(rl,u):Ra.addScaledVector(rl.sub(e),u))}e.add(Ra)}return e}raycast(t,e){const n=this.geometry,s=this.material,o=this.matrixWorld;s!==void 0&&(n.boundingSphere===null&&n.computeBoundingSphere(),ya.copy(n.boundingSphere),ya.applyMatrix4(o),$s.copy(t.ray).recast(t.near),!(ya.containsPoint($s.origin)===!1&&($s.intersectSphere(ya,ed)===null||$s.origin.distanceToSquared(ed)>(t.far-t.near)**2))&&(td.copy(o).invert(),$s.copy(t.ray).applyMatrix4(td),!(n.boundingBox!==null&&$s.intersectsBox(n.boundingBox)===!1)&&this._computeIntersections(t,e,$s)))}_computeIntersections(t,e,n){let s;const o=this.geometry,a=this.material,r=o.index,c=o.attributes.position,l=o.attributes.uv,u=o.attributes.uv1,d=o.attributes.normal,f=o.groups,h=o.drawRange;if(r!==null)if(Array.isArray(a))for(let p=0,_=f.length;p<_;p++){const m=f[p],g=a[m.materialIndex],S=Math.max(m.start,h.start),x=Math.min(r.count,Math.min(m.start+m.count,h.start+h.count));for(let M=S,I=x;M<I;M+=3){const P=r.getX(M),U=r.getX(M+1),w=r.getX(M+2);s=Ca(this,g,t,n,l,u,d,P,U,w),s&&(s.faceIndex=Math.floor(M/3),s.face.materialIndex=m.materialIndex,e.push(s))}}else{const p=Math.max(0,h.start),_=Math.min(r.count,h.start+h.count);for(let m=p,g=_;m<g;m+=3){const S=r.getX(m),x=r.getX(m+1),M=r.getX(m+2);s=Ca(this,a,t,n,l,u,d,S,x,M),s&&(s.faceIndex=Math.floor(m/3),e.push(s))}}else if(c!==void 0)if(Array.isArray(a))for(let p=0,_=f.length;p<_;p++){const m=f[p],g=a[m.materialIndex],S=Math.max(m.start,h.start),x=Math.min(c.count,Math.min(m.start+m.count,h.start+h.count));for(let M=S,I=x;M<I;M+=3){const P=M,U=M+1,w=M+2;s=Ca(this,g,t,n,l,u,d,P,U,w),s&&(s.faceIndex=Math.floor(M/3),s.face.materialIndex=m.materialIndex,e.push(s))}}else{const p=Math.max(0,h.start),_=Math.min(c.count,h.start+h.count);for(let m=p,g=_;m<g;m+=3){const S=m,x=m+1,M=m+2;s=Ca(this,a,t,n,l,u,d,S,x,M),s&&(s.faceIndex=Math.floor(m/3),e.push(s))}}}}function y0(i,t,e,n,s,o,a,r){let c;if(t.side===1?c=n.intersectTriangle(a,o,s,!0,r):c=n.intersectTriangle(s,o,a,t.side===0,r),c===null)return null;ba.copy(r),ba.applyMatrix4(i.matrixWorld);const l=e.ray.origin.distanceTo(ba);return l<e.near||l>e.far?null:{distance:l,point:ba.clone(),object:i}}function Ca(i,t,e,n,s,o,a,r,c,l){i.getVertexPosition(r,Ta),i.getVertexPosition(c,Ea),i.getVertexPosition(l,Aa);const u=y0(i,t,e,n,Ta,Ea,Aa,nd);if(u){const d=new D;Ri.getBarycoord(nd,Ta,Ea,Aa,d),s&&(u.uv=Ri.getInterpolatedAttribute(s,r,c,l,d,new bt)),o&&(u.uv1=Ri.getInterpolatedAttribute(o,r,c,l,d,new bt)),a&&(u.normal=Ri.getInterpolatedAttribute(a,r,c,l,d,new D),u.normal.dot(n.direction)>0&&u.normal.multiplyScalar(-1));const f={a:r,b:c,c:l,normal:new D,materialIndex:0};Ri.getNormal(Ta,Ea,Aa,f.normal),u.face=f,u.barycoord=d}return u}class la extends dn{constructor(t=1,e=1,n=1,s=1,o=1,a=1){super(),this.type="BoxGeometry",this.parameters={width:t,height:e,depth:n,widthSegments:s,heightSegments:o,depthSegments:a};const r=this;s=Math.floor(s),o=Math.floor(o),a=Math.floor(a);const c=[],l=[],u=[],d=[];let f=0,h=0;p("z","y","x",-1,-1,n,e,t,a,o,0),p("z","y","x",1,-1,n,e,-t,a,o,1),p("x","z","y",1,1,t,n,e,s,a,2),p("x","z","y",1,-1,t,n,-e,s,a,3),p("x","y","z",1,-1,t,e,n,s,o,4),p("x","y","z",-1,-1,t,e,-n,s,o,5),this.setIndex(c),this.setAttribute("position",new pe(l,3)),this.setAttribute("normal",new pe(u,3)),this.setAttribute("uv",new pe(d,2));function p(_,m,g,S,x,M,I,P,U,w,T){const A=M/U,b=I/w,E=M/2,y=I/2,v=P/2,C=U+1,G=w+1;let N=0,R=0;const L=new D;for(let F=0;F<G;F++){const Y=F*b-y;for(let H=0;H<C;H++){const k=H*A-E;L[_]=k*S,L[m]=Y*x,L[g]=v,l.push(L.x,L.y,L.z),L[_]=0,L[m]=0,L[g]=P>0?1:-1,u.push(L.x,L.y,L.z),d.push(H/U),d.push(1-F/w),N+=1}}for(let F=0;F<w;F++)for(let Y=0;Y<U;Y++){const H=f+Y+C*F,k=f+Y+C*(F+1),z=f+(Y+1)+C*(F+1),q=f+(Y+1)+C*F;c.push(H,k,q),c.push(k,z,q),R+=6}r.addGroup(h,R,T),h+=R,f+=N}}copy(t){return super.copy(t),this.parameters=Object.assign({},t.parameters),this}static fromJSON(t){return new la(t.width,t.height,t.depth,t.widthSegments,t.heightSegments,t.depthSegments)}}function lr(i){const t={};for(const e in i){t[e]={};for(const n in i[e]){const s=i[e][n];s&&(s.isColor||s.isMatrix3||s.isMatrix4||s.isVector2||s.isVector3||s.isVector4||s.isTexture||s.isQuaternion)?s.isRenderTargetTexture?(console.warn("UniformsUtils: Textures of render targets cannot be cloned via cloneUniforms() or mergeUniforms()."),t[e][n]=null):t[e][n]=s.clone():Array.isArray(s)?t[e][n]=s.slice():t[e][n]=s}}return t}function Gn(i){const t={};for(let e=0;e<i.length;e++){const n=lr(i[e]);for(const s in n)t[s]=n[s]}return t}function T0(i){const t=[];for(let e=0;e<i.length;e++)t.push(i[e].clone());return t}function Qh(i){const t=i.getRenderTarget();return t===null?i.outputColorSpace:t.isXRRenderTarget===!0?t.texture.colorSpace:fe.workingColorSpace}const ns={clone:lr,merge:Gn};var E0=`void main() {
	gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
}`,A0=`void main() {
	gl_FragColor = vec4( 1.0, 0.0, 0.0, 1.0 );
}`;class Fe extends Ts{constructor(t){super(),this.isShaderMaterial=!0,this.type="ShaderMaterial",this.defines={},this.uniforms={},this.uniformsGroups=[],this.vertexShader=E0,this.fragmentShader=A0,this.linewidth=1,this.wireframe=!1,this.wireframeLinewidth=1,this.fog=!1,this.lights=!1,this.clipping=!1,this.forceSinglePass=!0,this.extensions={clipCullDistance:!1,multiDraw:!1},this.defaultAttributeValues={color:[1,1,1],uv:[0,0],uv1:[0,0]},this.index0AttributeName=void 0,this.uniformsNeedUpdate=!1,this.glslVersion=null,t!==void 0&&this.setValues(t)}copy(t){return super.copy(t),this.fragmentShader=t.fragmentShader,this.vertexShader=t.vertexShader,this.uniforms=lr(t.uniforms),this.uniformsGroups=T0(t.uniformsGroups),this.defines=Object.assign({},t.defines),this.wireframe=t.wireframe,this.wireframeLinewidth=t.wireframeLinewidth,this.fog=t.fog,this.lights=t.lights,this.clipping=t.clipping,this.extensions=Object.assign({},t.extensions),this.glslVersion=t.glslVersion,this}toJSON(t){const e=super.toJSON(t);e.glslVersion=this.glslVersion,e.uniforms={};for(const s in this.uniforms){const a=this.uniforms[s].value;a&&a.isTexture?e.uniforms[s]={type:"t",value:a.toJSON(t).uuid}:a&&a.isColor?e.uniforms[s]={type:"c",value:a.getHex()}:a&&a.isVector2?e.uniforms[s]={type:"v2",value:a.toArray()}:a&&a.isVector3?e.uniforms[s]={type:"v3",value:a.toArray()}:a&&a.isVector4?e.uniforms[s]={type:"v4",value:a.toArray()}:a&&a.isMatrix3?e.uniforms[s]={type:"m3",value:a.toArray()}:a&&a.isMatrix4?e.uniforms[s]={type:"m4",value:a.toArray()}:e.uniforms[s]={value:a}}Object.keys(this.defines).length>0&&(e.defines=this.defines),e.vertexShader=this.vertexShader,e.fragmentShader=this.fragmentShader,e.lights=this.lights,e.clipping=this.clipping;const n={};for(const s in this.extensions)this.extensions[s]===!0&&(n[s]=!0);return Object.keys(n).length>0&&(e.extensions=n),e}}class jh extends ke{constructor(){super(),this.isCamera=!0,this.type="Camera",this.matrixWorldInverse=new Nt,this.projectionMatrix=new Nt,this.projectionMatrixInverse=new Nt,this.coordinateSystem=2e3}copy(t,e){return super.copy(t,e),this.matrixWorldInverse.copy(t.matrixWorldInverse),this.projectionMatrix.copy(t.projectionMatrix),this.projectionMatrixInverse.copy(t.projectionMatrixInverse),this.coordinateSystem=t.coordinateSystem,this}getWorldDirection(t){return super.getWorldDirection(t).negate()}updateMatrixWorld(t){super.updateMatrixWorld(t),this.matrixWorldInverse.copy(this.matrixWorld).invert()}updateWorldMatrix(t,e){super.updateWorldMatrix(t,e),this.matrixWorldInverse.copy(this.matrixWorld).invert()}clone(){return new this.constructor().copy(this)}}const ws=new D,id=new bt,sd=new bt;class ci extends jh{constructor(t=50,e=1,n=.1,s=2e3){super(),this.isPerspectiveCamera=!0,this.type="PerspectiveCamera",this.fov=t,this.zoom=1,this.near=n,this.far=s,this.focus=10,this.aspect=e,this.view=null,this.filmGauge=35,this.filmOffset=0,this.updateProjectionMatrix()}copy(t,e){return super.copy(t,e),this.fov=t.fov,this.zoom=t.zoom,this.near=t.near,this.far=t.far,this.focus=t.focus,this.aspect=t.aspect,this.view=t.view===null?null:Object.assign({},t.view),this.filmGauge=t.filmGauge,this.filmOffset=t.filmOffset,this}setFocalLength(t){const e=.5*this.getFilmHeight()/t;this.fov=cr*2*Math.atan(e),this.updateProjectionMatrix()}getFocalLength(){const t=Math.tan(qr*.5*this.fov);return .5*this.getFilmHeight()/t}getEffectiveFOV(){return cr*2*Math.atan(Math.tan(qr*.5*this.fov)/this.zoom)}getFilmWidth(){return this.filmGauge*Math.min(this.aspect,1)}getFilmHeight(){return this.filmGauge/Math.max(this.aspect,1)}getViewBounds(t,e,n){ws.set(-1,-1,.5).applyMatrix4(this.projectionMatrixInverse),e.set(ws.x,ws.y).multiplyScalar(-t/ws.z),ws.set(1,1,.5).applyMatrix4(this.projectionMatrixInverse),n.set(ws.x,ws.y).multiplyScalar(-t/ws.z)}getViewSize(t,e){return this.getViewBounds(t,id,sd),e.subVectors(sd,id)}setViewOffset(t,e,n,s,o,a){this.aspect=t/e,this.view===null&&(this.view={enabled:!0,fullWidth:1,fullHeight:1,offsetX:0,offsetY:0,width:1,height:1}),this.view.enabled=!0,this.view.fullWidth=t,this.view.fullHeight=e,this.view.offsetX=n,this.view.offsetY=s,this.view.width=o,this.view.height=a,this.updateProjectionMatrix()}clearViewOffset(){this.view!==null&&(this.view.enabled=!1),this.updateProjectionMatrix()}updateProjectionMatrix(){const t=this.near;let e=t*Math.tan(qr*.5*this.fov)/this.zoom,n=2*e,s=this.aspect*n,o=-.5*s;const a=this.view;if(this.view!==null&&this.view.enabled){const c=a.fullWidth,l=a.fullHeight;o+=a.offsetX*s/c,e-=a.offsetY*n/l,s*=a.width/c,n*=a.height/l}const r=this.filmOffset;r!==0&&(o+=t*r/this.getFilmWidth()),this.projectionMatrix.makePerspective(o,o+s,e,e-n,t,this.far,this.coordinateSystem),this.projectionMatrixInverse.copy(this.projectionMatrix).invert()}toJSON(t){const e=super.toJSON(t);return e.object.fov=this.fov,e.object.zoom=this.zoom,e.object.near=this.near,e.object.far=this.far,e.object.focus=this.focus,e.object.aspect=this.aspect,this.view!==null&&(e.object.view=Object.assign({},this.view)),e.object.filmGauge=this.filmGauge,e.object.filmOffset=this.filmOffset,e}}const Co=-90,wo=1;class R0 extends ke{constructor(t,e,n){super(),this.type="CubeCamera",this.renderTarget=n,this.coordinateSystem=null,this.activeMipmapLevel=0;const s=new ci(Co,wo,t,e);s.layers=this.layers,this.add(s);const o=new ci(Co,wo,t,e);o.layers=this.layers,this.add(o);const a=new ci(Co,wo,t,e);a.layers=this.layers,this.add(a);const r=new ci(Co,wo,t,e);r.layers=this.layers,this.add(r);const c=new ci(Co,wo,t,e);c.layers=this.layers,this.add(c);const l=new ci(Co,wo,t,e);l.layers=this.layers,this.add(l)}updateCoordinateSystem(){const t=this.coordinateSystem,e=this.children.concat(),[n,s,o,a,r,c]=e;for(const l of e)this.remove(l);if(t===2e3)n.up.set(0,1,0),n.lookAt(1,0,0),s.up.set(0,1,0),s.lookAt(-1,0,0),o.up.set(0,0,-1),o.lookAt(0,1,0),a.up.set(0,0,1),a.lookAt(0,-1,0),r.up.set(0,1,0),r.lookAt(0,0,1),c.up.set(0,1,0),c.lookAt(0,0,-1);else if(t===2001)n.up.set(0,-1,0),n.lookAt(-1,0,0),s.up.set(0,-1,0),s.lookAt(1,0,0),o.up.set(0,0,1),o.lookAt(0,1,0),a.up.set(0,0,-1),a.lookAt(0,-1,0),r.up.set(0,-1,0),r.lookAt(0,0,1),c.up.set(0,-1,0),c.lookAt(0,0,-1);else throw new Error("THREE.CubeCamera.updateCoordinateSystem(): Invalid coordinate system: "+t);for(const l of e)this.add(l),l.updateMatrixWorld()}update(t,e){this.parent===null&&this.updateMatrixWorld();const{renderTarget:n,activeMipmapLevel:s}=this;this.coordinateSystem!==t.coordinateSystem&&(this.coordinateSystem=t.coordinateSystem,this.updateCoordinateSystem());const[o,a,r,c,l,u]=this.children,d=t.getRenderTarget(),f=t.getActiveCubeFace(),h=t.getActiveMipmapLevel(),p=t.xr.enabled;t.xr.enabled=!1;const _=n.texture.generateMipmaps;n.texture.generateMipmaps=!1,t.setRenderTarget(n,0,s),t.render(e,o),t.setRenderTarget(n,1,s),t.render(e,a),t.setRenderTarget(n,2,s),t.render(e,r),t.setRenderTarget(n,3,s),t.render(e,c),t.setRenderTarget(n,4,s),t.render(e,l),n.texture.generateMipmaps=_,t.setRenderTarget(n,5,s),t.render(e,u),t.setRenderTarget(d,f,h),t.xr.enabled=p,n.texture.needsPMREMUpdate=!0}}class Jh extends In{constructor(t,e,n,s,o,a,r,c,l,u){t=t!==void 0?t:[],e=e!==void 0?e:301,super(t,e,n,s,o,a,r,c,l,u),this.isCubeTexture=!0,this.flipY=!1}get images(){return this.image}set images(t){this.image=t}}class b0 extends li{constructor(t=1,e={}){super(t,t,e),this.isWebGLCubeRenderTarget=!0;const n={width:t,height:t,depth:1},s=[n,n,n,n,n,n];this.texture=new Jh(s,e.mapping,e.wrapS,e.wrapT,e.magFilter,e.minFilter,e.format,e.type,e.anisotropy,e.colorSpace),this.texture.isRenderTargetTexture=!0,this.texture.generateMipmaps=e.generateMipmaps!==void 0?e.generateMipmaps:!1,this.texture.minFilter=e.minFilter!==void 0?e.minFilter:1006}fromEquirectangularTexture(t,e){this.texture.type=e.type,this.texture.colorSpace=e.colorSpace,this.texture.generateMipmaps=e.generateMipmaps,this.texture.minFilter=e.minFilter,this.texture.magFilter=e.magFilter;const n={uniforms:{tEquirect:{value:null}},vertexShader:`

				varying vec3 vWorldDirection;

				vec3 transformDirection( in vec3 dir, in mat4 matrix ) {

					return normalize( ( matrix * vec4( dir, 0.0 ) ).xyz );

				}

				void main() {

					vWorldDirection = transformDirection( position, modelMatrix );

					#include <begin_vertex>
					#include <project_vertex>

				}
			`,fragmentShader:`

				uniform sampler2D tEquirect;

				varying vec3 vWorldDirection;

				#include <common>

				void main() {

					vec3 direction = normalize( vWorldDirection );

					vec2 sampleUV = equirectUv( direction );

					gl_FragColor = texture2D( tEquirect, sampleUV );

				}
			`},s=new la(5,5,5),o=new Fe({name:"CubemapFromEquirect",uniforms:lr(n.uniforms),vertexShader:n.vertexShader,fragmentShader:n.fragmentShader,side:1,blending:0});o.uniforms.tEquirect.value=e;const a=new ve(s,o),r=e.minFilter;return e.minFilter===1008&&(e.minFilter=1006),new R0(1,10,this).update(t,a),e.minFilter=r,a.geometry.dispose(),a.material.dispose(),this}clear(t,e,n,s){const o=t.getRenderTarget();for(let a=0;a<6;a++)t.setRenderTarget(this,a),t.clear(e,n,s);t.setRenderTarget(o)}}class vx extends ke{constructor(){super(),this.isScene=!0,this.type="Scene",this.background=null,this.environment=null,this.fog=null,this.backgroundBlurriness=0,this.backgroundIntensity=1,this.backgroundRotation=new en,this.environmentIntensity=1,this.environmentRotation=new en,this.overrideMaterial=null,typeof __THREE_DEVTOOLS__<"u"&&__THREE_DEVTOOLS__.dispatchEvent(new CustomEvent("observe",{detail:this}))}copy(t,e){return super.copy(t,e),t.background!==null&&(this.background=t.background.clone()),t.environment!==null&&(this.environment=t.environment.clone()),t.fog!==null&&(this.fog=t.fog.clone()),this.backgroundBlurriness=t.backgroundBlurriness,this.backgroundIntensity=t.backgroundIntensity,this.backgroundRotation.copy(t.backgroundRotation),this.environmentIntensity=t.environmentIntensity,this.environmentRotation.copy(t.environmentRotation),t.overrideMaterial!==null&&(this.overrideMaterial=t.overrideMaterial.clone()),this.matrixAutoUpdate=t.matrixAutoUpdate,this}toJSON(t){const e=super.toJSON(t);return this.fog!==null&&(e.object.fog=this.fog.toJSON()),this.backgroundBlurriness>0&&(e.object.backgroundBlurriness=this.backgroundBlurriness),this.backgroundIntensity!==1&&(e.object.backgroundIntensity=this.backgroundIntensity),e.object.backgroundRotation=this.backgroundRotation.toArray(),this.environmentIntensity!==1&&(e.object.environmentIntensity=this.environmentIntensity),e.object.environmentRotation=this.environmentRotation.toArray(),e}}class C0{constructor(t,e){this.isInterleavedBuffer=!0,this.array=t,this.stride=e,this.count=t!==void 0?t.length/e:0,this.usage=35044,this.updateRanges=[],this.version=0,this.uuid=Ms()}onUploadCallback(){}set needsUpdate(t){t===!0&&this.version++}setUsage(t){return this.usage=t,this}addUpdateRange(t,e){this.updateRanges.push({start:t,count:e})}clearUpdateRanges(){this.updateRanges.length=0}copy(t){return this.array=new t.array.constructor(t.array),this.count=t.count,this.stride=t.stride,this.usage=t.usage,this}copyAt(t,e,n){t*=this.stride,n*=e.stride;for(let s=0,o=this.stride;s<o;s++)this.array[t+s]=e.array[n+s];return this}set(t,e=0){return this.array.set(t,e),this}clone(t){t.arrayBuffers===void 0&&(t.arrayBuffers={}),this.array.buffer._uuid===void 0&&(this.array.buffer._uuid=Ms()),t.arrayBuffers[this.array.buffer._uuid]===void 0&&(t.arrayBuffers[this.array.buffer._uuid]=this.array.slice(0).buffer);const e=new this.array.constructor(t.arrayBuffers[this.array.buffer._uuid]),n=new this.constructor(e,this.stride);return n.setUsage(this.usage),n}onUpload(t){return this.onUploadCallback=t,this}toJSON(t){return t.arrayBuffers===void 0&&(t.arrayBuffers={}),this.array.buffer._uuid===void 0&&(this.array.buffer._uuid=Ms()),t.arrayBuffers[this.array.buffer._uuid]===void 0&&(t.arrayBuffers[this.array.buffer._uuid]=Array.from(new Uint32Array(this.array.buffer))),{uuid:this.uuid,buffer:this.array.buffer._uuid,type:this.array.constructor.name,stride:this.stride}}}const Un=new D;class Tc{constructor(t,e,n,s=!1){this.isInterleavedBufferAttribute=!0,this.name="",this.data=t,this.itemSize=e,this.offset=n,this.normalized=s}get count(){return this.data.count}get array(){return this.data.array}set needsUpdate(t){this.data.needsUpdate=t}applyMatrix4(t){for(let e=0,n=this.data.count;e<n;e++)Un.fromBufferAttribute(this,e),Un.applyMatrix4(t),this.setXYZ(e,Un.x,Un.y,Un.z);return this}applyNormalMatrix(t){for(let e=0,n=this.count;e<n;e++)Un.fromBufferAttribute(this,e),Un.applyNormalMatrix(t),this.setXYZ(e,Un.x,Un.y,Un.z);return this}transformDirection(t){for(let e=0,n=this.count;e<n;e++)Un.fromBufferAttribute(this,e),Un.transformDirection(t),this.setXYZ(e,Un.x,Un.y,Un.z);return this}getComponent(t,e){let n=this.array[t*this.data.stride+this.offset+e];return this.normalized&&(n=Hi(n,this.array)),n}setComponent(t,e,n){return this.normalized&&(n=Ae(n,this.array)),this.data.array[t*this.data.stride+this.offset+e]=n,this}setX(t,e){return this.normalized&&(e=Ae(e,this.array)),this.data.array[t*this.data.stride+this.offset]=e,this}setY(t,e){return this.normalized&&(e=Ae(e,this.array)),this.data.array[t*this.data.stride+this.offset+1]=e,this}setZ(t,e){return this.normalized&&(e=Ae(e,this.array)),this.data.array[t*this.data.stride+this.offset+2]=e,this}setW(t,e){return this.normalized&&(e=Ae(e,this.array)),this.data.array[t*this.data.stride+this.offset+3]=e,this}getX(t){let e=this.data.array[t*this.data.stride+this.offset];return this.normalized&&(e=Hi(e,this.array)),e}getY(t){let e=this.data.array[t*this.data.stride+this.offset+1];return this.normalized&&(e=Hi(e,this.array)),e}getZ(t){let e=this.data.array[t*this.data.stride+this.offset+2];return this.normalized&&(e=Hi(e,this.array)),e}getW(t){let e=this.data.array[t*this.data.stride+this.offset+3];return this.normalized&&(e=Hi(e,this.array)),e}setXY(t,e,n){return t=t*this.data.stride+this.offset,this.normalized&&(e=Ae(e,this.array),n=Ae(n,this.array)),this.data.array[t+0]=e,this.data.array[t+1]=n,this}setXYZ(t,e,n,s){return t=t*this.data.stride+this.offset,this.normalized&&(e=Ae(e,this.array),n=Ae(n,this.array),s=Ae(s,this.array)),this.data.array[t+0]=e,this.data.array[t+1]=n,this.data.array[t+2]=s,this}setXYZW(t,e,n,s,o){return t=t*this.data.stride+this.offset,this.normalized&&(e=Ae(e,this.array),n=Ae(n,this.array),s=Ae(s,this.array),o=Ae(o,this.array)),this.data.array[t+0]=e,this.data.array[t+1]=n,this.data.array[t+2]=s,this.data.array[t+3]=o,this}clone(t){if(t===void 0){console.log("THREE.InterleavedBufferAttribute.clone(): Cloning an interleaved buffer attribute will de-interleave buffer data.");const e=[];for(let n=0;n<this.count;n++){const s=n*this.data.stride+this.offset;for(let o=0;o<this.itemSize;o++)e.push(this.data.array[s+o])}return new bi(new this.array.constructor(e),this.itemSize,this.normalized)}else return t.interleavedBuffers===void 0&&(t.interleavedBuffers={}),t.interleavedBuffers[this.data.uuid]===void 0&&(t.interleavedBuffers[this.data.uuid]=this.data.clone(t)),new Tc(t.interleavedBuffers[this.data.uuid],this.itemSize,this.offset,this.normalized)}toJSON(t){if(t===void 0){console.log("THREE.InterleavedBufferAttribute.toJSON(): Serializing an interleaved buffer attribute will de-interleave buffer data.");const e=[];for(let n=0;n<this.count;n++){const s=n*this.data.stride+this.offset;for(let o=0;o<this.itemSize;o++)e.push(this.data.array[s+o])}return{itemSize:this.itemSize,type:this.array.constructor.name,array:e,normalized:this.normalized}}else return t.interleavedBuffers===void 0&&(t.interleavedBuffers={}),t.interleavedBuffers[this.data.uuid]===void 0&&(t.interleavedBuffers[this.data.uuid]=this.data.toJSON(t)),{isInterleavedBufferAttribute:!0,itemSize:this.itemSize,data:this.data.uuid,offset:this.offset,normalized:this.normalized}}}class w0 extends Ts{constructor(t){super(),this.isSpriteMaterial=!0,this.type="SpriteMaterial",this.color=new zt(16777215),this.map=null,this.alphaMap=null,this.rotation=0,this.sizeAttenuation=!0,this.transparent=!0,this.fog=!0,this.setValues(t)}copy(t){return super.copy(t),this.color.copy(t.color),this.map=t.map,this.alphaMap=t.alphaMap,this.rotation=t.rotation,this.sizeAttenuation=t.sizeAttenuation,this.fog=t.fog,this}}let Lo;const Tr=new D,Po=new D,Io=new D,Do=new bt,Er=new bt,tf=new Nt,wa=new D,Ar=new D,La=new D,od=new bt,al=new bt,rd=new bt;class xx extends ke{constructor(t=new w0){if(super(),this.isSprite=!0,this.type="Sprite",Lo===void 0){Lo=new dn;const e=new Float32Array([-.5,-.5,0,0,0,.5,-.5,0,1,0,.5,.5,0,1,1,-.5,.5,0,0,1]),n=new C0(e,5);Lo.setIndex([0,1,2,0,2,3]),Lo.setAttribute("position",new Tc(n,3,0,!1)),Lo.setAttribute("uv",new Tc(n,2,3,!1))}this.geometry=Lo,this.material=t,this.center=new bt(.5,.5)}raycast(t,e){t.camera===null&&console.error('THREE.Sprite: "Raycaster.camera" needs to be set in order to raycast against sprites.'),Po.setFromMatrixScale(this.matrixWorld),tf.copy(t.camera.matrixWorld),this.modelViewMatrix.multiplyMatrices(t.camera.matrixWorldInverse,this.matrixWorld),Io.setFromMatrixPosition(this.modelViewMatrix),t.camera.isPerspectiveCamera&&this.material.sizeAttenuation===!1&&Po.multiplyScalar(-Io.z);const n=this.material.rotation;let s,o;n!==0&&(o=Math.cos(n),s=Math.sin(n));const a=this.center;Pa(wa.set(-.5,-.5,0),Io,a,Po,s,o),Pa(Ar.set(.5,-.5,0),Io,a,Po,s,o),Pa(La.set(.5,.5,0),Io,a,Po,s,o),od.set(0,0),al.set(1,0),rd.set(1,1);let r=t.ray.intersectTriangle(wa,Ar,La,!1,Tr);if(r===null&&(Pa(Ar.set(-.5,.5,0),Io,a,Po,s,o),al.set(0,1),r=t.ray.intersectTriangle(wa,La,Ar,!1,Tr),r===null))return;const c=t.ray.origin.distanceTo(Tr);c<t.near||c>t.far||e.push({distance:c,point:Tr.clone(),uv:Ri.getInterpolation(Tr,wa,Ar,La,od,al,rd,new bt),face:null,object:this})}copy(t,e){return super.copy(t,e),t.center!==void 0&&this.center.copy(t.center),this.material=t.material,this}}function Pa(i,t,e,n,s,o){Do.subVectors(i,e).addScalar(.5).multiply(n),s!==void 0?(Er.x=o*Do.x-s*Do.y,Er.y=s*Do.x+o*Do.y):Er.copy(Do),i.copy(t),i.x+=Er.x,i.y+=Er.y,i.applyMatrix4(tf)}class _u extends In{constructor(t=null,e=1,n=1,s,o,a,r,c,l=1003,u=1003,d,f){super(null,a,r,c,l,u,s,o,d,f),this.isDataTexture=!0,this.image={data:t,width:e,height:n},this.generateMipmaps=!1,this.flipY=!1,this.unpackAlignment=1}}class iu extends bi{constructor(t,e,n,s=1){super(t,e,n),this.isInstancedBufferAttribute=!0,this.meshPerAttribute=s}copy(t){return super.copy(t),this.meshPerAttribute=t.meshPerAttribute,this}toJSON(){const t=super.toJSON();return t.meshPerAttribute=this.meshPerAttribute,t.isInstancedBufferAttribute=!0,t}}const Uo=new Nt,ad=new Nt,Ia=[],cd=new cn,L0=new Nt,Rr=new ve,br=new Ci;class P0 extends ve{constructor(t,e,n){super(t,e),this.isInstancedMesh=!0,this.instanceMatrix=new iu(new Float32Array(n*16),16),this.instanceColor=null,this.morphTexture=null,this.count=n,this.boundingBox=null,this.boundingSphere=null;for(let s=0;s<n;s++)this.setMatrixAt(s,L0)}computeBoundingBox(){const t=this.geometry,e=this.count;this.boundingBox===null&&(this.boundingBox=new cn),t.boundingBox===null&&t.computeBoundingBox(),this.boundingBox.makeEmpty();for(let n=0;n<e;n++)this.getMatrixAt(n,Uo),cd.copy(t.boundingBox).applyMatrix4(Uo),this.boundingBox.union(cd)}computeBoundingSphere(){const t=this.geometry,e=this.count;this.boundingSphere===null&&(this.boundingSphere=new Ci),t.boundingSphere===null&&t.computeBoundingSphere(),this.boundingSphere.makeEmpty();for(let n=0;n<e;n++)this.getMatrixAt(n,Uo),br.copy(t.boundingSphere).applyMatrix4(Uo),this.boundingSphere.union(br)}copy(t,e){return super.copy(t,e),this.instanceMatrix.copy(t.instanceMatrix),t.morphTexture!==null&&(this.morphTexture=t.morphTexture.clone()),t.instanceColor!==null&&(this.instanceColor=t.instanceColor.clone()),this.count=t.count,t.boundingBox!==null&&(this.boundingBox=t.boundingBox.clone()),t.boundingSphere!==null&&(this.boundingSphere=t.boundingSphere.clone()),this}getColorAt(t,e){e.fromArray(this.instanceColor.array,t*3)}getMatrixAt(t,e){e.fromArray(this.instanceMatrix.array,t*16)}getMorphAt(t,e){const n=e.morphTargetInfluences,s=this.morphTexture.source.data.data,o=n.length+1,a=t*o+1;for(let r=0;r<n.length;r++)n[r]=s[a+r]}raycast(t,e){const n=this.matrixWorld,s=this.count;if(Rr.geometry=this.geometry,Rr.material=this.material,Rr.material!==void 0&&(this.boundingSphere===null&&this.computeBoundingSphere(),br.copy(this.boundingSphere),br.applyMatrix4(n),t.ray.intersectsSphere(br)!==!1))for(let o=0;o<s;o++){this.getMatrixAt(o,Uo),ad.multiplyMatrices(n,Uo),Rr.matrixWorld=ad,Rr.raycast(t,Ia);for(let a=0,r=Ia.length;a<r;a++){const c=Ia[a];c.instanceId=o,c.object=this,e.push(c)}Ia.length=0}}setColorAt(t,e){this.instanceColor===null&&(this.instanceColor=new iu(new Float32Array(this.instanceMatrix.count*3).fill(1),3)),e.toArray(this.instanceColor.array,t*3)}setMatrixAt(t,e){e.toArray(this.instanceMatrix.array,t*16)}setMorphAt(t,e){const n=e.morphTargetInfluences,s=n.length+1;this.morphTexture===null&&(this.morphTexture=new _u(new Float32Array(s*this.count),s,this.count,1028,1015));const o=this.morphTexture.source.data.data;let a=0;for(let l=0;l<n.length;l++)a+=n[l];const r=this.geometry.morphTargetsRelative?1:1-a,c=s*t;o[c]=r,o.set(n,c+1)}updateMorphTargets(){}dispose(){return this.dispatchEvent({type:"dispose"}),this.morphTexture!==null&&(this.morphTexture.dispose(),this.morphTexture=null),this}}const cl=new D,I0=new D,D0=new ie;class eo{constructor(t=new D(1,0,0),e=0){this.isPlane=!0,this.normal=t,this.constant=e}set(t,e){return this.normal.copy(t),this.constant=e,this}setComponents(t,e,n,s){return this.normal.set(t,e,n),this.constant=s,this}setFromNormalAndCoplanarPoint(t,e){return this.normal.copy(t),this.constant=-e.dot(this.normal),this}setFromCoplanarPoints(t,e,n){const s=cl.subVectors(n,e).cross(I0.subVectors(t,e)).normalize();return this.setFromNormalAndCoplanarPoint(s,t),this}copy(t){return this.normal.copy(t.normal),this.constant=t.constant,this}normalize(){const t=1/this.normal.length();return this.normal.multiplyScalar(t),this.constant*=t,this}negate(){return this.constant*=-1,this.normal.negate(),this}distanceToPoint(t){return this.normal.dot(t)+this.constant}distanceToSphere(t){return this.distanceToPoint(t.center)-t.radius}projectPoint(t,e){return e.copy(t).addScaledVector(this.normal,-this.distanceToPoint(t))}intersectLine(t,e){const n=t.delta(cl),s=this.normal.dot(n);if(s===0)return this.distanceToPoint(t.start)===0?e.copy(t.start):null;const o=-(t.start.dot(this.normal)+this.constant)/s;return o<0||o>1?null:e.copy(t.start).addScaledVector(n,o)}intersectsLine(t){const e=this.distanceToPoint(t.start),n=this.distanceToPoint(t.end);return e<0&&n>0||n<0&&e>0}intersectsBox(t){return t.intersectsPlane(this)}intersectsSphere(t){return t.intersectsPlane(this)}coplanarPoint(t){return t.copy(this.normal).multiplyScalar(-this.constant)}applyMatrix4(t,e){const n=e||D0.getNormalMatrix(t),s=this.coplanarPoint(cl).applyMatrix4(t),o=this.normal.applyMatrix3(n).normalize();return this.constant=-s.dot(o),this}translate(t){return this.constant-=t.dot(this.normal),this}equals(t){return t.normal.equals(this.normal)&&t.constant===this.constant}clone(){return new this.constructor().copy(this)}}const Zs=new Ci,Da=new D;class vu{constructor(t=new eo,e=new eo,n=new eo,s=new eo,o=new eo,a=new eo){this.planes=[t,e,n,s,o,a]}set(t,e,n,s,o,a){const r=this.planes;return r[0].copy(t),r[1].copy(e),r[2].copy(n),r[3].copy(s),r[4].copy(o),r[5].copy(a),this}copy(t){const e=this.planes;for(let n=0;n<6;n++)e[n].copy(t.planes[n]);return this}setFromProjectionMatrix(t,e=2e3){const n=this.planes,s=t.elements,o=s[0],a=s[1],r=s[2],c=s[3],l=s[4],u=s[5],d=s[6],f=s[7],h=s[8],p=s[9],_=s[10],m=s[11],g=s[12],S=s[13],x=s[14],M=s[15];if(n[0].setComponents(c-o,f-l,m-h,M-g).normalize(),n[1].setComponents(c+o,f+l,m+h,M+g).normalize(),n[2].setComponents(c+a,f+u,m+p,M+S).normalize(),n[3].setComponents(c-a,f-u,m-p,M-S).normalize(),n[4].setComponents(c-r,f-d,m-_,M-x).normalize(),e===2e3)n[5].setComponents(c+r,f+d,m+_,M+x).normalize();else if(e===2001)n[5].setComponents(r,d,_,x).normalize();else throw new Error("THREE.Frustum.setFromProjectionMatrix(): Invalid coordinate system: "+e);return this}intersectsObject(t){if(t.boundingSphere!==void 0)t.boundingSphere===null&&t.computeBoundingSphere(),Zs.copy(t.boundingSphere).applyMatrix4(t.matrixWorld);else{const e=t.geometry;e.boundingSphere===null&&e.computeBoundingSphere(),Zs.copy(e.boundingSphere).applyMatrix4(t.matrixWorld)}return this.intersectsSphere(Zs)}intersectsSprite(t){return Zs.center.set(0,0,0),Zs.radius=.7071067811865476,Zs.applyMatrix4(t.matrixWorld),this.intersectsSphere(Zs)}intersectsSphere(t){const e=this.planes,n=t.center,s=-t.radius;for(let o=0;o<6;o++)if(e[o].distanceToPoint(n)<s)return!1;return!0}intersectsBox(t){const e=this.planes;for(let n=0;n<6;n++){const s=e[n];if(Da.x=s.normal.x>0?t.max.x:t.min.x,Da.y=s.normal.y>0?t.max.y:t.min.y,Da.z=s.normal.z>0?t.max.z:t.min.z,s.distanceToPoint(Da)<0)return!1}return!0}containsPoint(t){const e=this.planes;for(let n=0;n<6;n++)if(e[n].distanceToPoint(t)<0)return!1;return!0}clone(){return new this.constructor().copy(this)}}class U0 extends Ts{constructor(t){super(),this.isLineBasicMaterial=!0,this.type="LineBasicMaterial",this.color=new zt(16777215),this.map=null,this.linewidth=1,this.linecap="round",this.linejoin="round",this.fog=!0,this.setValues(t)}copy(t){return super.copy(t),this.color.copy(t.color),this.map=t.map,this.linewidth=t.linewidth,this.linecap=t.linecap,this.linejoin=t.linejoin,this.fog=t.fog,this}}const Ec=new D,Ac=new D,ld=new Nt,Cr=new Dc,Ua=new Ci,ll=new D,ud=new D;class B0 extends ke{constructor(t=new dn,e=new U0){super(),this.isLine=!0,this.type="Line",this.geometry=t,this.material=e,this.updateMorphTargets()}copy(t,e){return super.copy(t,e),this.material=Array.isArray(t.material)?t.material.slice():t.material,this.geometry=t.geometry,this}computeLineDistances(){const t=this.geometry;if(t.index===null){const e=t.attributes.position,n=[0];for(let s=1,o=e.count;s<o;s++)Ec.fromBufferAttribute(e,s-1),Ac.fromBufferAttribute(e,s),n[s]=n[s-1],n[s]+=Ec.distanceTo(Ac);t.setAttribute("lineDistance",new pe(n,1))}else console.warn("THREE.Line.computeLineDistances(): Computation only possible with non-indexed BufferGeometry.");return this}raycast(t,e){const n=this.geometry,s=this.matrixWorld,o=t.params.Line.threshold,a=n.drawRange;if(n.boundingSphere===null&&n.computeBoundingSphere(),Ua.copy(n.boundingSphere),Ua.applyMatrix4(s),Ua.radius+=o,t.ray.intersectsSphere(Ua)===!1)return;ld.copy(s).invert(),Cr.copy(t.ray).applyMatrix4(ld);const r=o/((this.scale.x+this.scale.y+this.scale.z)/3),c=r*r,l=this.isLineSegments?2:1,u=n.index,f=n.attributes.position;if(u!==null){const h=Math.max(0,a.start),p=Math.min(u.count,a.start+a.count);for(let _=h,m=p-1;_<m;_+=l){const g=u.getX(_),S=u.getX(_+1),x=Ba(this,t,Cr,c,g,S);x&&e.push(x)}if(this.isLineLoop){const _=u.getX(p-1),m=u.getX(h),g=Ba(this,t,Cr,c,_,m);g&&e.push(g)}}else{const h=Math.max(0,a.start),p=Math.min(f.count,a.start+a.count);for(let _=h,m=p-1;_<m;_+=l){const g=Ba(this,t,Cr,c,_,_+1);g&&e.push(g)}if(this.isLineLoop){const _=Ba(this,t,Cr,c,p-1,h);_&&e.push(_)}}}updateMorphTargets(){const e=this.geometry.morphAttributes,n=Object.keys(e);if(n.length>0){const s=e[n[0]];if(s!==void 0){this.morphTargetInfluences=[],this.morphTargetDictionary={};for(let o=0,a=s.length;o<a;o++){const r=s[o].name||String(o);this.morphTargetInfluences.push(0),this.morphTargetDictionary[r]=o}}}}}function Ba(i,t,e,n,s,o){const a=i.geometry.attributes.position;if(Ec.fromBufferAttribute(a,s),Ac.fromBufferAttribute(a,o),e.distanceSqToSegment(Ec,Ac,ll,ud)>n)return;ll.applyMatrix4(i.matrixWorld);const c=t.ray.origin.distanceTo(ll);if(!(c<t.near||c>t.far))return{distance:c,point:ud.clone().applyMatrix4(i.matrixWorld),index:s,face:null,faceIndex:null,barycoord:null,object:i}}const dd=new D,hd=new D;class Mx extends B0{constructor(t,e){super(t,e),this.isLineSegments=!0,this.type="LineSegments"}computeLineDistances(){const t=this.geometry;if(t.index===null){const e=t.attributes.position,n=[];for(let s=0,o=e.count;s<o;s+=2)dd.fromBufferAttribute(e,s),hd.fromBufferAttribute(e,s+1),n[s]=s===0?0:n[s-1],n[s+1]=n[s]+dd.distanceTo(hd);t.setAttribute("lineDistance",new pe(n,1))}else console.warn("THREE.LineSegments.computeLineDistances(): Computation only possible with non-indexed BufferGeometry.");return this}}class N0 extends Ts{constructor(t){super(),this.isPointsMaterial=!0,this.type="PointsMaterial",this.color=new zt(16777215),this.map=null,this.alphaMap=null,this.size=1,this.sizeAttenuation=!0,this.fog=!0,this.setValues(t)}copy(t){return super.copy(t),this.color.copy(t.color),this.map=t.map,this.alphaMap=t.alphaMap,this.size=t.size,this.sizeAttenuation=t.sizeAttenuation,this.fog=t.fog,this}}const fd=new Nt,su=new Dc,Na=new Ci,Fa=new D;class Sx extends ke{constructor(t=new dn,e=new N0){super(),this.isPoints=!0,this.type="Points",this.geometry=t,this.material=e,this.updateMorphTargets()}copy(t,e){return super.copy(t,e),this.material=Array.isArray(t.material)?t.material.slice():t.material,this.geometry=t.geometry,this}raycast(t,e){const n=this.geometry,s=this.matrixWorld,o=t.params.Points.threshold,a=n.drawRange;if(n.boundingSphere===null&&n.computeBoundingSphere(),Na.copy(n.boundingSphere),Na.applyMatrix4(s),Na.radius+=o,t.ray.intersectsSphere(Na)===!1)return;fd.copy(s).invert(),su.copy(t.ray).applyMatrix4(fd);const r=o/((this.scale.x+this.scale.y+this.scale.z)/3),c=r*r,l=n.index,d=n.attributes.position;if(l!==null){const f=Math.max(0,a.start),h=Math.min(l.count,a.start+a.count);for(let p=f,_=h;p<_;p++){const m=l.getX(p);Fa.fromBufferAttribute(d,m),pd(Fa,m,c,s,t,e,this)}}else{const f=Math.max(0,a.start),h=Math.min(d.count,a.start+a.count);for(let p=f,_=h;p<_;p++)Fa.fromBufferAttribute(d,p),pd(Fa,p,c,s,t,e,this)}}updateMorphTargets(){const e=this.geometry.morphAttributes,n=Object.keys(e);if(n.length>0){const s=e[n[0]];if(s!==void 0){this.morphTargetInfluences=[],this.morphTargetDictionary={};for(let o=0,a=s.length;o<a;o++){const r=s[o].name||String(o);this.morphTargetInfluences.push(0),this.morphTargetDictionary[r]=o}}}}}function pd(i,t,e,n,s,o,a){const r=su.distanceSqToPoint(i);if(r<e){const c=new D;su.closestPointToPoint(i,c),c.applyMatrix4(n);const l=s.ray.origin.distanceTo(c);if(l<s.near||l>s.far)return;o.push({distance:l,distanceToRay:Math.sqrt(r),point:c,index:t,face:null,faceIndex:null,barycoord:null,object:a})}}class Xe extends ke{constructor(){super(),this.isGroup=!0,this.type="Group"}}class yx extends In{constructor(t,e,n,s,o,a,r,c,l){super(t,e,n,s,o,a,r,c,l),this.isCanvasTexture=!0,this.needsUpdate=!0}}class xu extends In{constructor(t,e,n,s,o,a,r,c,l,u=1026){if(u!==1026&&u!==1027)throw new Error("DepthTexture format must be either THREE.DepthFormat or THREE.DepthStencilFormat");n===void 0&&u===1026&&(n=1014),n===void 0&&u===1027&&(n=1020),super(null,s,o,a,r,c,u,n,l),this.isDepthTexture=!0,this.image={width:t,height:e},this.magFilter=r!==void 0?r:1003,this.minFilter=c!==void 0?c:1003,this.flipY=!1,this.generateMipmaps=!1,this.compareFunction=null}copy(t){return super.copy(t),this.compareFunction=t.compareFunction,this}toJSON(t){const e=super.toJSON(t);return this.compareFunction!==null&&(e.compareFunction=this.compareFunction),e}}class ss{constructor(){this.type="Curve",this.arcLengthDivisions=200}getPoint(){return console.warn("THREE.Curve: .getPoint() not implemented."),null}getPointAt(t,e){const n=this.getUtoTmapping(t);return this.getPoint(n,e)}getPoints(t=5){const e=[];for(let n=0;n<=t;n++)e.push(this.getPoint(n/t));return e}getSpacedPoints(t=5){const e=[];for(let n=0;n<=t;n++)e.push(this.getPointAt(n/t));return e}getLength(){const t=this.getLengths();return t[t.length-1]}getLengths(t=this.arcLengthDivisions){if(this.cacheArcLengths&&this.cacheArcLengths.length===t+1&&!this.needsUpdate)return this.cacheArcLengths;this.needsUpdate=!1;const e=[];let n,s=this.getPoint(0),o=0;e.push(0);for(let a=1;a<=t;a++)n=this.getPoint(a/t),o+=n.distanceTo(s),e.push(o),s=n;return this.cacheArcLengths=e,e}updateArcLengths(){this.needsUpdate=!0,this.getLengths()}getUtoTmapping(t,e){const n=this.getLengths();let s=0;const o=n.length;let a;e?a=e:a=t*n[o-1];let r=0,c=o-1,l;for(;r<=c;)if(s=Math.floor(r+(c-r)/2),l=n[s]-a,l<0)r=s+1;else if(l>0)c=s-1;else{c=s;break}if(s=c,n[s]===a)return s/(o-1);const u=n[s],f=n[s+1]-u,h=(a-u)/f;return(s+h)/(o-1)}getTangent(t,e){let s=t-1e-4,o=t+1e-4;s<0&&(s=0),o>1&&(o=1);const a=this.getPoint(s),r=this.getPoint(o),c=e||(a.isVector2?new bt:new D);return c.copy(r).sub(a).normalize(),c}getTangentAt(t,e){const n=this.getUtoTmapping(t);return this.getTangent(n,e)}computeFrenetFrames(t,e){const n=new D,s=[],o=[],a=[],r=new D,c=new Nt;for(let h=0;h<=t;h++){const p=h/t;s[h]=this.getTangentAt(p,new D)}o[0]=new D,a[0]=new D;let l=Number.MAX_VALUE;const u=Math.abs(s[0].x),d=Math.abs(s[0].y),f=Math.abs(s[0].z);u<=l&&(l=u,n.set(1,0,0)),d<=l&&(l=d,n.set(0,1,0)),f<=l&&n.set(0,0,1),r.crossVectors(s[0],n).normalize(),o[0].crossVectors(s[0],r),a[0].crossVectors(s[0],o[0]);for(let h=1;h<=t;h++){if(o[h]=o[h-1].clone(),a[h]=a[h-1].clone(),r.crossVectors(s[h-1],s[h]),r.length()>Number.EPSILON){r.normalize();const p=Math.acos(ae(s[h-1].dot(s[h]),-1,1));o[h].applyMatrix4(c.makeRotationAxis(r,p))}a[h].crossVectors(s[h],o[h])}if(e===!0){let h=Math.acos(ae(o[0].dot(o[t]),-1,1));h/=t,s[0].dot(r.crossVectors(o[0],o[t]))>0&&(h=-h);for(let p=1;p<=t;p++)o[p].applyMatrix4(c.makeRotationAxis(s[p],h*p)),a[p].crossVectors(s[p],o[p])}return{tangents:s,normals:o,binormals:a}}clone(){return new this.constructor().copy(this)}copy(t){return this.arcLengthDivisions=t.arcLengthDivisions,this}toJSON(){const t={metadata:{version:4.6,type:"Curve",generator:"Curve.toJSON"}};return t.arcLengthDivisions=this.arcLengthDivisions,t.type=this.type,t}fromJSON(t){return this.arcLengthDivisions=t.arcLengthDivisions,this}}class Mu extends ss{constructor(t=0,e=0,n=1,s=1,o=0,a=Math.PI*2,r=!1,c=0){super(),this.isEllipseCurve=!0,this.type="EllipseCurve",this.aX=t,this.aY=e,this.xRadius=n,this.yRadius=s,this.aStartAngle=o,this.aEndAngle=a,this.aClockwise=r,this.aRotation=c}getPoint(t,e=new bt){const n=e,s=Math.PI*2;let o=this.aEndAngle-this.aStartAngle;const a=Math.abs(o)<Number.EPSILON;for(;o<0;)o+=s;for(;o>s;)o-=s;o<Number.EPSILON&&(a?o=0:o=s),this.aClockwise===!0&&!a&&(o===s?o=-s:o=o-s);const r=this.aStartAngle+t*o;let c=this.aX+this.xRadius*Math.cos(r),l=this.aY+this.yRadius*Math.sin(r);if(this.aRotation!==0){const u=Math.cos(this.aRotation),d=Math.sin(this.aRotation),f=c-this.aX,h=l-this.aY;c=f*u-h*d+this.aX,l=f*d+h*u+this.aY}return n.set(c,l)}copy(t){return super.copy(t),this.aX=t.aX,this.aY=t.aY,this.xRadius=t.xRadius,this.yRadius=t.yRadius,this.aStartAngle=t.aStartAngle,this.aEndAngle=t.aEndAngle,this.aClockwise=t.aClockwise,this.aRotation=t.aRotation,this}toJSON(){const t=super.toJSON();return t.aX=this.aX,t.aY=this.aY,t.xRadius=this.xRadius,t.yRadius=this.yRadius,t.aStartAngle=this.aStartAngle,t.aEndAngle=this.aEndAngle,t.aClockwise=this.aClockwise,t.aRotation=this.aRotation,t}fromJSON(t){return super.fromJSON(t),this.aX=t.aX,this.aY=t.aY,this.xRadius=t.xRadius,this.yRadius=t.yRadius,this.aStartAngle=t.aStartAngle,this.aEndAngle=t.aEndAngle,this.aClockwise=t.aClockwise,this.aRotation=t.aRotation,this}}class F0 extends Mu{constructor(t,e,n,s,o,a){super(t,e,n,n,s,o,a),this.isArcCurve=!0,this.type="ArcCurve"}}function Su(){let i=0,t=0,e=0,n=0;function s(o,a,r,c){i=o,t=r,e=-3*o+3*a-2*r-c,n=2*o-2*a+r+c}return{initCatmullRom:function(o,a,r,c,l){s(a,r,l*(r-o),l*(c-a))},initNonuniformCatmullRom:function(o,a,r,c,l,u,d){let f=(a-o)/l-(r-o)/(l+u)+(r-a)/u,h=(r-a)/u-(c-a)/(u+d)+(c-r)/d;f*=u,h*=u,s(a,r,f,h)},calc:function(o){const a=o*o,r=a*o;return i+t*o+e*a+n*r}}}const Ga=new D,ul=new Su,dl=new Su,hl=new Su;class G0 extends ss{constructor(t=[],e=!1,n="centripetal",s=.5){super(),this.isCatmullRomCurve3=!0,this.type="CatmullRomCurve3",this.points=t,this.closed=e,this.curveType=n,this.tension=s}getPoint(t,e=new D){const n=e,s=this.points,o=s.length,a=(o-(this.closed?0:1))*t;let r=Math.floor(a),c=a-r;this.closed?r+=r>0?0:(Math.floor(Math.abs(r)/o)+1)*o:c===0&&r===o-1&&(r=o-2,c=1);let l,u;this.closed||r>0?l=s[(r-1)%o]:(Ga.subVectors(s[0],s[1]).add(s[0]),l=Ga);const d=s[r%o],f=s[(r+1)%o];if(this.closed||r+2<o?u=s[(r+2)%o]:(Ga.subVectors(s[o-1],s[o-2]).add(s[o-1]),u=Ga),this.curveType==="centripetal"||this.curveType==="chordal"){const h=this.curveType==="chordal"?.5:.25;let p=Math.pow(l.distanceToSquared(d),h),_=Math.pow(d.distanceToSquared(f),h),m=Math.pow(f.distanceToSquared(u),h);_<1e-4&&(_=1),p<1e-4&&(p=_),m<1e-4&&(m=_),ul.initNonuniformCatmullRom(l.x,d.x,f.x,u.x,p,_,m),dl.initNonuniformCatmullRom(l.y,d.y,f.y,u.y,p,_,m),hl.initNonuniformCatmullRom(l.z,d.z,f.z,u.z,p,_,m)}else this.curveType==="catmullrom"&&(ul.initCatmullRom(l.x,d.x,f.x,u.x,this.tension),dl.initCatmullRom(l.y,d.y,f.y,u.y,this.tension),hl.initCatmullRom(l.z,d.z,f.z,u.z,this.tension));return n.set(ul.calc(c),dl.calc(c),hl.calc(c)),n}copy(t){super.copy(t),this.points=[];for(let e=0,n=t.points.length;e<n;e++){const s=t.points[e];this.points.push(s.clone())}return this.closed=t.closed,this.curveType=t.curveType,this.tension=t.tension,this}toJSON(){const t=super.toJSON();t.points=[];for(let e=0,n=this.points.length;e<n;e++){const s=this.points[e];t.points.push(s.toArray())}return t.closed=this.closed,t.curveType=this.curveType,t.tension=this.tension,t}fromJSON(t){super.fromJSON(t),this.points=[];for(let e=0,n=t.points.length;e<n;e++){const s=t.points[e];this.points.push(new D().fromArray(s))}return this.closed=t.closed,this.curveType=t.curveType,this.tension=t.tension,this}}function md(i,t,e,n,s){const o=(n-t)*.5,a=(s-e)*.5,r=i*i,c=i*r;return(2*e-2*n+o+a)*c+(-3*e+3*n-2*o-a)*r+o*i+e}function O0(i,t){const e=1-i;return e*e*t}function z0(i,t){return 2*(1-i)*i*t}function H0(i,t){return i*i*t}function Zr(i,t,e,n){return O0(i,t)+z0(i,e)+H0(i,n)}function k0(i,t){const e=1-i;return e*e*e*t}function V0(i,t){const e=1-i;return 3*e*e*i*t}function W0(i,t){return 3*(1-i)*i*i*t}function Y0(i,t){return i*i*i*t}function Qr(i,t,e,n,s){return k0(i,t)+V0(i,e)+W0(i,n)+Y0(i,s)}class ef extends ss{constructor(t=new bt,e=new bt,n=new bt,s=new bt){super(),this.isCubicBezierCurve=!0,this.type="CubicBezierCurve",this.v0=t,this.v1=e,this.v2=n,this.v3=s}getPoint(t,e=new bt){const n=e,s=this.v0,o=this.v1,a=this.v2,r=this.v3;return n.set(Qr(t,s.x,o.x,a.x,r.x),Qr(t,s.y,o.y,a.y,r.y)),n}copy(t){return super.copy(t),this.v0.copy(t.v0),this.v1.copy(t.v1),this.v2.copy(t.v2),this.v3.copy(t.v3),this}toJSON(){const t=super.toJSON();return t.v0=this.v0.toArray(),t.v1=this.v1.toArray(),t.v2=this.v2.toArray(),t.v3=this.v3.toArray(),t}fromJSON(t){return super.fromJSON(t),this.v0.fromArray(t.v0),this.v1.fromArray(t.v1),this.v2.fromArray(t.v2),this.v3.fromArray(t.v3),this}}class K0 extends ss{constructor(t=new D,e=new D,n=new D,s=new D){super(),this.isCubicBezierCurve3=!0,this.type="CubicBezierCurve3",this.v0=t,this.v1=e,this.v2=n,this.v3=s}getPoint(t,e=new D){const n=e,s=this.v0,o=this.v1,a=this.v2,r=this.v3;return n.set(Qr(t,s.x,o.x,a.x,r.x),Qr(t,s.y,o.y,a.y,r.y),Qr(t,s.z,o.z,a.z,r.z)),n}copy(t){return super.copy(t),this.v0.copy(t.v0),this.v1.copy(t.v1),this.v2.copy(t.v2),this.v3.copy(t.v3),this}toJSON(){const t=super.toJSON();return t.v0=this.v0.toArray(),t.v1=this.v1.toArray(),t.v2=this.v2.toArray(),t.v3=this.v3.toArray(),t}fromJSON(t){return super.fromJSON(t),this.v0.fromArray(t.v0),this.v1.fromArray(t.v1),this.v2.fromArray(t.v2),this.v3.fromArray(t.v3),this}}class nf extends ss{constructor(t=new bt,e=new bt){super(),this.isLineCurve=!0,this.type="LineCurve",this.v1=t,this.v2=e}getPoint(t,e=new bt){const n=e;return t===1?n.copy(this.v2):(n.copy(this.v2).sub(this.v1),n.multiplyScalar(t).add(this.v1)),n}getPointAt(t,e){return this.getPoint(t,e)}getTangent(t,e=new bt){return e.subVectors(this.v2,this.v1).normalize()}getTangentAt(t,e){return this.getTangent(t,e)}copy(t){return super.copy(t),this.v1.copy(t.v1),this.v2.copy(t.v2),this}toJSON(){const t=super.toJSON();return t.v1=this.v1.toArray(),t.v2=this.v2.toArray(),t}fromJSON(t){return super.fromJSON(t),this.v1.fromArray(t.v1),this.v2.fromArray(t.v2),this}}class X0 extends ss{constructor(t=new D,e=new D){super(),this.isLineCurve3=!0,this.type="LineCurve3",this.v1=t,this.v2=e}getPoint(t,e=new D){const n=e;return t===1?n.copy(this.v2):(n.copy(this.v2).sub(this.v1),n.multiplyScalar(t).add(this.v1)),n}getPointAt(t,e){return this.getPoint(t,e)}getTangent(t,e=new D){return e.subVectors(this.v2,this.v1).normalize()}getTangentAt(t,e){return this.getTangent(t,e)}copy(t){return super.copy(t),this.v1.copy(t.v1),this.v2.copy(t.v2),this}toJSON(){const t=super.toJSON();return t.v1=this.v1.toArray(),t.v2=this.v2.toArray(),t}fromJSON(t){return super.fromJSON(t),this.v1.fromArray(t.v1),this.v2.fromArray(t.v2),this}}class sf extends ss{constructor(t=new bt,e=new bt,n=new bt){super(),this.isQuadraticBezierCurve=!0,this.type="QuadraticBezierCurve",this.v0=t,this.v1=e,this.v2=n}getPoint(t,e=new bt){const n=e,s=this.v0,o=this.v1,a=this.v2;return n.set(Zr(t,s.x,o.x,a.x),Zr(t,s.y,o.y,a.y)),n}copy(t){return super.copy(t),this.v0.copy(t.v0),this.v1.copy(t.v1),this.v2.copy(t.v2),this}toJSON(){const t=super.toJSON();return t.v0=this.v0.toArray(),t.v1=this.v1.toArray(),t.v2=this.v2.toArray(),t}fromJSON(t){return super.fromJSON(t),this.v0.fromArray(t.v0),this.v1.fromArray(t.v1),this.v2.fromArray(t.v2),this}}class q0 extends ss{constructor(t=new D,e=new D,n=new D){super(),this.isQuadraticBezierCurve3=!0,this.type="QuadraticBezierCurve3",this.v0=t,this.v1=e,this.v2=n}getPoint(t,e=new D){const n=e,s=this.v0,o=this.v1,a=this.v2;return n.set(Zr(t,s.x,o.x,a.x),Zr(t,s.y,o.y,a.y),Zr(t,s.z,o.z,a.z)),n}copy(t){return super.copy(t),this.v0.copy(t.v0),this.v1.copy(t.v1),this.v2.copy(t.v2),this}toJSON(){const t=super.toJSON();return t.v0=this.v0.toArray(),t.v1=this.v1.toArray(),t.v2=this.v2.toArray(),t}fromJSON(t){return super.fromJSON(t),this.v0.fromArray(t.v0),this.v1.fromArray(t.v1),this.v2.fromArray(t.v2),this}}class of extends ss{constructor(t=[]){super(),this.isSplineCurve=!0,this.type="SplineCurve",this.points=t}getPoint(t,e=new bt){const n=e,s=this.points,o=(s.length-1)*t,a=Math.floor(o),r=o-a,c=s[a===0?a:a-1],l=s[a],u=s[a>s.length-2?s.length-1:a+1],d=s[a>s.length-3?s.length-1:a+2];return n.set(md(r,c.x,l.x,u.x,d.x),md(r,c.y,l.y,u.y,d.y)),n}copy(t){super.copy(t),this.points=[];for(let e=0,n=t.points.length;e<n;e++){const s=t.points[e];this.points.push(s.clone())}return this}toJSON(){const t=super.toJSON();t.points=[];for(let e=0,n=this.points.length;e<n;e++){const s=this.points[e];t.points.push(s.toArray())}return t}fromJSON(t){super.fromJSON(t),this.points=[];for(let e=0,n=t.points.length;e<n;e++){const s=t.points[e];this.points.push(new bt().fromArray(s))}return this}}var gd=Object.freeze({__proto__:null,ArcCurve:F0,CatmullRomCurve3:G0,CubicBezierCurve:ef,CubicBezierCurve3:K0,EllipseCurve:Mu,LineCurve:nf,LineCurve3:X0,QuadraticBezierCurve:sf,QuadraticBezierCurve3:q0,SplineCurve:of});class $0 extends ss{constructor(){super(),this.type="CurvePath",this.curves=[],this.autoClose=!1}add(t){this.curves.push(t)}closePath(){const t=this.curves[0].getPoint(0),e=this.curves[this.curves.length-1].getPoint(1);if(!t.equals(e)){const n=t.isVector2===!0?"LineCurve":"LineCurve3";this.curves.push(new gd[n](e,t))}return this}getPoint(t,e){const n=t*this.getLength(),s=this.getCurveLengths();let o=0;for(;o<s.length;){if(s[o]>=n){const a=s[o]-n,r=this.curves[o],c=r.getLength(),l=c===0?0:1-a/c;return r.getPointAt(l,e)}o++}return null}getLength(){const t=this.getCurveLengths();return t[t.length-1]}updateArcLengths(){this.needsUpdate=!0,this.cacheLengths=null,this.getCurveLengths()}getCurveLengths(){if(this.cacheLengths&&this.cacheLengths.length===this.curves.length)return this.cacheLengths;const t=[];let e=0;for(let n=0,s=this.curves.length;n<s;n++)e+=this.curves[n].getLength(),t.push(e);return this.cacheLengths=t,t}getSpacedPoints(t=40){const e=[];for(let n=0;n<=t;n++)e.push(this.getPoint(n/t));return this.autoClose&&e.push(e[0]),e}getPoints(t=12){const e=[];let n;for(let s=0,o=this.curves;s<o.length;s++){const a=o[s],r=a.isEllipseCurve?t*2:a.isLineCurve||a.isLineCurve3?1:a.isSplineCurve?t*a.points.length:t,c=a.getPoints(r);for(let l=0;l<c.length;l++){const u=c[l];n&&n.equals(u)||(e.push(u),n=u)}}return this.autoClose&&e.length>1&&!e[e.length-1].equals(e[0])&&e.push(e[0]),e}copy(t){super.copy(t),this.curves=[];for(let e=0,n=t.curves.length;e<n;e++){const s=t.curves[e];this.curves.push(s.clone())}return this.autoClose=t.autoClose,this}toJSON(){const t=super.toJSON();t.autoClose=this.autoClose,t.curves=[];for(let e=0,n=this.curves.length;e<n;e++){const s=this.curves[e];t.curves.push(s.toJSON())}return t}fromJSON(t){super.fromJSON(t),this.autoClose=t.autoClose,this.curves=[];for(let e=0,n=t.curves.length;e<n;e++){const s=t.curves[e];this.curves.push(new gd[s.type]().fromJSON(s))}return this}}class Z0 extends $0{constructor(t){super(),this.type="Path",this.currentPoint=new bt,t&&this.setFromPoints(t)}setFromPoints(t){this.moveTo(t[0].x,t[0].y);for(let e=1,n=t.length;e<n;e++)this.lineTo(t[e].x,t[e].y);return this}moveTo(t,e){return this.currentPoint.set(t,e),this}lineTo(t,e){const n=new nf(this.currentPoint.clone(),new bt(t,e));return this.curves.push(n),this.currentPoint.set(t,e),this}quadraticCurveTo(t,e,n,s){const o=new sf(this.currentPoint.clone(),new bt(t,e),new bt(n,s));return this.curves.push(o),this.currentPoint.set(n,s),this}bezierCurveTo(t,e,n,s,o,a){const r=new ef(this.currentPoint.clone(),new bt(t,e),new bt(n,s),new bt(o,a));return this.curves.push(r),this.currentPoint.set(o,a),this}splineThru(t){const e=[this.currentPoint.clone()].concat(t),n=new of(e);return this.curves.push(n),this.currentPoint.copy(t[t.length-1]),this}arc(t,e,n,s,o,a){const r=this.currentPoint.x,c=this.currentPoint.y;return this.absarc(t+r,e+c,n,s,o,a),this}absarc(t,e,n,s,o,a){return this.absellipse(t,e,n,n,s,o,a),this}ellipse(t,e,n,s,o,a,r,c){const l=this.currentPoint.x,u=this.currentPoint.y;return this.absellipse(t+l,e+u,n,s,o,a,r,c),this}absellipse(t,e,n,s,o,a,r,c){const l=new Mu(t,e,n,s,o,a,r,c);if(this.curves.length>0){const d=l.getPoint(0);d.equals(this.currentPoint)||this.lineTo(d.x,d.y)}this.curves.push(l);const u=l.getPoint(1);return this.currentPoint.copy(u),this}copy(t){return super.copy(t),this.currentPoint.copy(t.currentPoint),this}toJSON(){const t=super.toJSON();return t.currentPoint=this.currentPoint.toArray(),t}fromJSON(t){return super.fromJSON(t),this.currentPoint.fromArray(t.currentPoint),this}}class yu extends dn{constructor(t=[new bt(0,-.5),new bt(.5,0),new bt(0,.5)],e=12,n=0,s=Math.PI*2){super(),this.type="LatheGeometry",this.parameters={points:t,segments:e,phiStart:n,phiLength:s},e=Math.floor(e),s=ae(s,0,Math.PI*2);const o=[],a=[],r=[],c=[],l=[],u=1/e,d=new D,f=new bt,h=new D,p=new D,_=new D;let m=0,g=0;for(let S=0;S<=t.length-1;S++)switch(S){case 0:m=t[S+1].x-t[S].x,g=t[S+1].y-t[S].y,h.x=g*1,h.y=-m,h.z=g*0,_.copy(h),h.normalize(),c.push(h.x,h.y,h.z);break;case t.length-1:c.push(_.x,_.y,_.z);break;default:m=t[S+1].x-t[S].x,g=t[S+1].y-t[S].y,h.x=g*1,h.y=-m,h.z=g*0,p.copy(h),h.x+=_.x,h.y+=_.y,h.z+=_.z,h.normalize(),c.push(h.x,h.y,h.z),_.copy(p)}for(let S=0;S<=e;S++){const x=n+S*u*s,M=Math.sin(x),I=Math.cos(x);for(let P=0;P<=t.length-1;P++){d.x=t[P].x*M,d.y=t[P].y,d.z=t[P].x*I,a.push(d.x,d.y,d.z),f.x=S/e,f.y=P/(t.length-1),r.push(f.x,f.y);const U=c[3*P+0]*M,w=c[3*P+1],T=c[3*P+0]*I;l.push(U,w,T)}}for(let S=0;S<e;S++)for(let x=0;x<t.length-1;x++){const M=x+S*t.length,I=M,P=M+t.length,U=M+t.length+1,w=M+1;o.push(I,P,w),o.push(U,w,P)}this.setIndex(o),this.setAttribute("position",new pe(a,3)),this.setAttribute("uv",new pe(r,2)),this.setAttribute("normal",new pe(l,3))}copy(t){return super.copy(t),this.parameters=Object.assign({},t.parameters),this}static fromJSON(t){return new yu(t.points,t.segments,t.phiStart,t.phiLength)}}class rf extends yu{constructor(t=1,e=1,n=4,s=8){const o=new Z0;o.absarc(0,-e/2,t,Math.PI*1.5,0),o.absarc(0,e/2,t,0,Math.PI*.5),super(o.getPoints(n),s),this.type="CapsuleGeometry",this.parameters={radius:t,length:e,capSegments:n,radialSegments:s}}static fromJSON(t){return new rf(t.radius,t.length,t.capSegments,t.radialSegments)}}class af extends dn{constructor(t=1,e=1,n=1,s=32,o=1,a=!1,r=0,c=Math.PI*2){super(),this.type="CylinderGeometry",this.parameters={radiusTop:t,radiusBottom:e,height:n,radialSegments:s,heightSegments:o,openEnded:a,thetaStart:r,thetaLength:c};const l=this;s=Math.floor(s),o=Math.floor(o);const u=[],d=[],f=[],h=[];let p=0;const _=[],m=n/2;let g=0;S(),a===!1&&(t>0&&x(!0),e>0&&x(!1)),this.setIndex(u),this.setAttribute("position",new pe(d,3)),this.setAttribute("normal",new pe(f,3)),this.setAttribute("uv",new pe(h,2));function S(){const M=new D,I=new D;let P=0;const U=(e-t)/n;for(let w=0;w<=o;w++){const T=[],A=w/o,b=A*(e-t)+t;for(let E=0;E<=s;E++){const y=E/s,v=y*c+r,C=Math.sin(v),G=Math.cos(v);I.x=b*C,I.y=-A*n+m,I.z=b*G,d.push(I.x,I.y,I.z),M.set(C,U,G).normalize(),f.push(M.x,M.y,M.z),h.push(y,1-A),T.push(p++)}_.push(T)}for(let w=0;w<s;w++)for(let T=0;T<o;T++){const A=_[T][w],b=_[T+1][w],E=_[T+1][w+1],y=_[T][w+1];(t>0||T!==0)&&(u.push(A,b,y),P+=3),(e>0||T!==o-1)&&(u.push(b,E,y),P+=3)}l.addGroup(g,P,0),g+=P}function x(M){const I=p,P=new bt,U=new D;let w=0;const T=M===!0?t:e,A=M===!0?1:-1;for(let E=1;E<=s;E++)d.push(0,m*A,0),f.push(0,A,0),h.push(.5,.5),p++;const b=p;for(let E=0;E<=s;E++){const v=E/s*c+r,C=Math.cos(v),G=Math.sin(v);U.x=T*G,U.y=m*A,U.z=T*C,d.push(U.x,U.y,U.z),f.push(0,A,0),P.x=C*.5+.5,P.y=G*.5*A+.5,h.push(P.x,P.y),p++}for(let E=0;E<s;E++){const y=I+E,v=b+E;M===!0?u.push(v,v+1,y):u.push(v+1,v,y),w+=3}l.addGroup(g,w,M===!0?1:2),g+=w}}copy(t){return super.copy(t),this.parameters=Object.assign({},t.parameters),this}static fromJSON(t){return new af(t.radiusTop,t.radiusBottom,t.height,t.radialSegments,t.heightSegments,t.openEnded,t.thetaStart,t.thetaLength)}}class Tu extends dn{constructor(t=[],e=[],n=1,s=0){super(),this.type="PolyhedronGeometry",this.parameters={vertices:t,indices:e,radius:n,detail:s};const o=[],a=[];r(s),l(n),u(),this.setAttribute("position",new pe(o,3)),this.setAttribute("normal",new pe(o.slice(),3)),this.setAttribute("uv",new pe(a,2)),s===0?this.computeVertexNormals():this.normalizeNormals();function r(S){const x=new D,M=new D,I=new D;for(let P=0;P<e.length;P+=3)h(e[P+0],x),h(e[P+1],M),h(e[P+2],I),c(x,M,I,S)}function c(S,x,M,I){const P=I+1,U=[];for(let w=0;w<=P;w++){U[w]=[];const T=S.clone().lerp(M,w/P),A=x.clone().lerp(M,w/P),b=P-w;for(let E=0;E<=b;E++)E===0&&w===P?U[w][E]=T:U[w][E]=T.clone().lerp(A,E/b)}for(let w=0;w<P;w++)for(let T=0;T<2*(P-w)-1;T++){const A=Math.floor(T/2);T%2===0?(f(U[w][A+1]),f(U[w+1][A]),f(U[w][A])):(f(U[w][A+1]),f(U[w+1][A+1]),f(U[w+1][A]))}}function l(S){const x=new D;for(let M=0;M<o.length;M+=3)x.x=o[M+0],x.y=o[M+1],x.z=o[M+2],x.normalize().multiplyScalar(S),o[M+0]=x.x,o[M+1]=x.y,o[M+2]=x.z}function u(){const S=new D;for(let x=0;x<o.length;x+=3){S.x=o[x+0],S.y=o[x+1],S.z=o[x+2];const M=m(S)/2/Math.PI+.5,I=g(S)/Math.PI+.5;a.push(M,1-I)}p(),d()}function d(){for(let S=0;S<a.length;S+=6){const x=a[S+0],M=a[S+2],I=a[S+4],P=Math.max(x,M,I),U=Math.min(x,M,I);P>.9&&U<.1&&(x<.2&&(a[S+0]+=1),M<.2&&(a[S+2]+=1),I<.2&&(a[S+4]+=1))}}function f(S){o.push(S.x,S.y,S.z)}function h(S,x){const M=S*3;x.x=t[M+0],x.y=t[M+1],x.z=t[M+2]}function p(){const S=new D,x=new D,M=new D,I=new D,P=new bt,U=new bt,w=new bt;for(let T=0,A=0;T<o.length;T+=9,A+=6){S.set(o[T+0],o[T+1],o[T+2]),x.set(o[T+3],o[T+4],o[T+5]),M.set(o[T+6],o[T+7],o[T+8]),P.set(a[A+0],a[A+1]),U.set(a[A+2],a[A+3]),w.set(a[A+4],a[A+5]),I.copy(S).add(x).add(M).divideScalar(3);const b=m(I);_(P,A+0,S,b),_(U,A+2,x,b),_(w,A+4,M,b)}}function _(S,x,M,I){I<0&&S.x===1&&(a[x]=S.x-1),M.x===0&&M.z===0&&(a[x]=I/2/Math.PI+.5)}function m(S){return Math.atan2(S.z,-S.x)}function g(S){return Math.atan2(-S.y,Math.sqrt(S.x*S.x+S.z*S.z))}}copy(t){return super.copy(t),this.parameters=Object.assign({},t.parameters),this}static fromJSON(t){return new Tu(t.vertices,t.indices,t.radius,t.details)}}class cf extends Tu{constructor(t=1,e=0){const n=(1+Math.sqrt(5))/2,s=[-1,n,0,1,n,0,-1,-n,0,1,-n,0,0,-1,n,0,1,n,0,-1,-n,0,1,-n,n,0,-1,n,0,1,-n,0,-1,-n,0,1],o=[0,11,5,0,5,1,0,1,7,0,7,10,0,10,11,1,5,9,5,11,4,11,10,2,10,7,6,7,1,8,3,9,4,3,4,2,3,2,6,3,6,8,3,8,9,4,9,5,2,4,11,6,2,10,8,6,7,9,8,1];super(s,o,t,e),this.type="IcosahedronGeometry",this.parameters={radius:t,detail:e}}static fromJSON(t){return new cf(t.radius,t.detail)}}class Uc extends dn{constructor(t=1,e=1,n=1,s=1){super(),this.type="PlaneGeometry",this.parameters={width:t,height:e,widthSegments:n,heightSegments:s};const o=t/2,a=e/2,r=Math.floor(n),c=Math.floor(s),l=r+1,u=c+1,d=t/r,f=e/c,h=[],p=[],_=[],m=[];for(let g=0;g<u;g++){const S=g*f-a;for(let x=0;x<l;x++){const M=x*d-o;p.push(M,-S,0),_.push(0,0,1),m.push(x/r),m.push(1-g/c)}}for(let g=0;g<c;g++)for(let S=0;S<r;S++){const x=S+l*g,M=S+l*(g+1),I=S+1+l*(g+1),P=S+1+l*g;h.push(x,M,P),h.push(M,I,P)}this.setIndex(h),this.setAttribute("position",new pe(p,3)),this.setAttribute("normal",new pe(_,3)),this.setAttribute("uv",new pe(m,2))}copy(t){return super.copy(t),this.parameters=Object.assign({},t.parameters),this}static fromJSON(t){return new Uc(t.width,t.height,t.widthSegments,t.heightSegments)}}class lf extends dn{constructor(t=.5,e=1,n=32,s=1,o=0,a=Math.PI*2){super(),this.type="RingGeometry",this.parameters={innerRadius:t,outerRadius:e,thetaSegments:n,phiSegments:s,thetaStart:o,thetaLength:a},n=Math.max(3,n),s=Math.max(1,s);const r=[],c=[],l=[],u=[];let d=t;const f=(e-t)/s,h=new D,p=new bt;for(let _=0;_<=s;_++){for(let m=0;m<=n;m++){const g=o+m/n*a;h.x=d*Math.cos(g),h.y=d*Math.sin(g),c.push(h.x,h.y,h.z),l.push(0,0,1),p.x=(h.x/e+1)/2,p.y=(h.y/e+1)/2,u.push(p.x,p.y)}d+=f}for(let _=0;_<s;_++){const m=_*(n+1);for(let g=0;g<n;g++){const S=g+m,x=S,M=S+n+1,I=S+n+2,P=S+1;r.push(x,M,P),r.push(M,I,P)}}this.setIndex(r),this.setAttribute("position",new pe(c,3)),this.setAttribute("normal",new pe(l,3)),this.setAttribute("uv",new pe(u,2))}copy(t){return super.copy(t),this.parameters=Object.assign({},t.parameters),this}static fromJSON(t){return new lf(t.innerRadius,t.outerRadius,t.thetaSegments,t.phiSegments,t.thetaStart,t.thetaLength)}}class jr extends dn{constructor(t=1,e=32,n=16,s=0,o=Math.PI*2,a=0,r=Math.PI){super(),this.type="SphereGeometry",this.parameters={radius:t,widthSegments:e,heightSegments:n,phiStart:s,phiLength:o,thetaStart:a,thetaLength:r},e=Math.max(3,Math.floor(e)),n=Math.max(2,Math.floor(n));const c=Math.min(a+r,Math.PI);let l=0;const u=[],d=new D,f=new D,h=[],p=[],_=[],m=[];for(let g=0;g<=n;g++){const S=[],x=g/n;let M=0;g===0&&a===0?M=.5/e:g===n&&c===Math.PI&&(M=-.5/e);for(let I=0;I<=e;I++){const P=I/e;d.x=-t*Math.cos(s+P*o)*Math.sin(a+x*r),d.y=t*Math.cos(a+x*r),d.z=t*Math.sin(s+P*o)*Math.sin(a+x*r),p.push(d.x,d.y,d.z),f.copy(d).normalize(),_.push(f.x,f.y,f.z),m.push(P+M,1-x),S.push(l++)}u.push(S)}for(let g=0;g<n;g++)for(let S=0;S<e;S++){const x=u[g][S+1],M=u[g][S],I=u[g+1][S],P=u[g+1][S+1];(g!==0||a>0)&&h.push(x,M,P),(g!==n-1||c<Math.PI)&&h.push(M,I,P)}this.setIndex(h),this.setAttribute("position",new pe(p,3)),this.setAttribute("normal",new pe(_,3)),this.setAttribute("uv",new pe(m,2))}copy(t){return super.copy(t),this.parameters=Object.assign({},t.parameters),this}static fromJSON(t){return new jr(t.radius,t.widthSegments,t.heightSegments,t.phiStart,t.phiLength,t.thetaStart,t.thetaLength)}}class uf extends dn{constructor(t=1,e=.4,n=12,s=48,o=Math.PI*2){super(),this.type="TorusGeometry",this.parameters={radius:t,tube:e,radialSegments:n,tubularSegments:s,arc:o},n=Math.floor(n),s=Math.floor(s);const a=[],r=[],c=[],l=[],u=new D,d=new D,f=new D;for(let h=0;h<=n;h++)for(let p=0;p<=s;p++){const _=p/s*o,m=h/n*Math.PI*2;d.x=(t+e*Math.cos(m))*Math.cos(_),d.y=(t+e*Math.cos(m))*Math.sin(_),d.z=e*Math.sin(m),r.push(d.x,d.y,d.z),u.x=t*Math.cos(_),u.y=t*Math.sin(_),f.subVectors(d,u).normalize(),c.push(f.x,f.y,f.z),l.push(p/s),l.push(h/n)}for(let h=1;h<=n;h++)for(let p=1;p<=s;p++){const _=(s+1)*h+p-1,m=(s+1)*(h-1)+p-1,g=(s+1)*(h-1)+p,S=(s+1)*h+p;a.push(_,m,S),a.push(m,g,S)}this.setIndex(a),this.setAttribute("position",new pe(r,3)),this.setAttribute("normal",new pe(c,3)),this.setAttribute("uv",new pe(l,2))}copy(t){return super.copy(t),this.parameters=Object.assign({},t.parameters),this}static fromJSON(t){return new uf(t.radius,t.tube,t.radialSegments,t.tubularSegments,t.arc)}}class Q0 extends Fe{constructor(t){super(t),this.isRawShaderMaterial=!0,this.type="RawShaderMaterial"}}class Pn extends Ts{constructor(t){super(),this.isMeshStandardMaterial=!0,this.type="MeshStandardMaterial",this.defines={STANDARD:""},this.color=new zt(16777215),this.roughness=1,this.metalness=0,this.map=null,this.lightMap=null,this.lightMapIntensity=1,this.aoMap=null,this.aoMapIntensity=1,this.emissive=new zt(0),this.emissiveIntensity=1,this.emissiveMap=null,this.bumpMap=null,this.bumpScale=1,this.normalMap=null,this.normalMapType=0,this.normalScale=new bt(1,1),this.displacementMap=null,this.displacementScale=1,this.displacementBias=0,this.roughnessMap=null,this.metalnessMap=null,this.alphaMap=null,this.envMap=null,this.envMapRotation=new en,this.envMapIntensity=1,this.wireframe=!1,this.wireframeLinewidth=1,this.wireframeLinecap="round",this.wireframeLinejoin="round",this.flatShading=!1,this.fog=!0,this.setValues(t)}copy(t){return super.copy(t),this.defines={STANDARD:""},this.color.copy(t.color),this.roughness=t.roughness,this.metalness=t.metalness,this.map=t.map,this.lightMap=t.lightMap,this.lightMapIntensity=t.lightMapIntensity,this.aoMap=t.aoMap,this.aoMapIntensity=t.aoMapIntensity,this.emissive.copy(t.emissive),this.emissiveMap=t.emissiveMap,this.emissiveIntensity=t.emissiveIntensity,this.bumpMap=t.bumpMap,this.bumpScale=t.bumpScale,this.normalMap=t.normalMap,this.normalMapType=t.normalMapType,this.normalScale.copy(t.normalScale),this.displacementMap=t.displacementMap,this.displacementScale=t.displacementScale,this.displacementBias=t.displacementBias,this.roughnessMap=t.roughnessMap,this.metalnessMap=t.metalnessMap,this.alphaMap=t.alphaMap,this.envMap=t.envMap,this.envMapRotation.copy(t.envMapRotation),this.envMapIntensity=t.envMapIntensity,this.wireframe=t.wireframe,this.wireframeLinewidth=t.wireframeLinewidth,this.wireframeLinecap=t.wireframeLinecap,this.wireframeLinejoin=t.wireframeLinejoin,this.flatShading=t.flatShading,this.fog=t.fog,this}}class fl extends Pn{constructor(t){super(),this.isMeshPhysicalMaterial=!0,this.defines={STANDARD:"",PHYSICAL:""},this.type="MeshPhysicalMaterial",this.anisotropyRotation=0,this.anisotropyMap=null,this.clearcoatMap=null,this.clearcoatRoughness=0,this.clearcoatRoughnessMap=null,this.clearcoatNormalScale=new bt(1,1),this.clearcoatNormalMap=null,this.ior=1.5,Object.defineProperty(this,"reflectivity",{get:function(){return ae(2.5*(this.ior-1)/(this.ior+1),0,1)},set:function(e){this.ior=(1+.4*e)/(1-.4*e)}}),this.iridescenceMap=null,this.iridescenceIOR=1.3,this.iridescenceThicknessRange=[100,400],this.iridescenceThicknessMap=null,this.sheenColor=new zt(0),this.sheenColorMap=null,this.sheenRoughness=1,this.sheenRoughnessMap=null,this.transmissionMap=null,this.thickness=0,this.thicknessMap=null,this.attenuationDistance=1/0,this.attenuationColor=new zt(1,1,1),this.specularIntensity=1,this.specularIntensityMap=null,this.specularColor=new zt(1,1,1),this.specularColorMap=null,this._anisotropy=0,this._clearcoat=0,this._dispersion=0,this._iridescence=0,this._sheen=0,this._transmission=0,this.setValues(t)}get anisotropy(){return this._anisotropy}set anisotropy(t){this._anisotropy>0!=t>0&&this.version++,this._anisotropy=t}get clearcoat(){return this._clearcoat}set clearcoat(t){this._clearcoat>0!=t>0&&this.version++,this._clearcoat=t}get iridescence(){return this._iridescence}set iridescence(t){this._iridescence>0!=t>0&&this.version++,this._iridescence=t}get dispersion(){return this._dispersion}set dispersion(t){this._dispersion>0!=t>0&&this.version++,this._dispersion=t}get sheen(){return this._sheen}set sheen(t){this._sheen>0!=t>0&&this.version++,this._sheen=t}get transmission(){return this._transmission}set transmission(t){this._transmission>0!=t>0&&this.version++,this._transmission=t}copy(t){return super.copy(t),this.defines={STANDARD:"",PHYSICAL:""},this.anisotropy=t.anisotropy,this.anisotropyRotation=t.anisotropyRotation,this.anisotropyMap=t.anisotropyMap,this.clearcoat=t.clearcoat,this.clearcoatMap=t.clearcoatMap,this.clearcoatRoughness=t.clearcoatRoughness,this.clearcoatRoughnessMap=t.clearcoatRoughnessMap,this.clearcoatNormalMap=t.clearcoatNormalMap,this.clearcoatNormalScale.copy(t.clearcoatNormalScale),this.dispersion=t.dispersion,this.ior=t.ior,this.iridescence=t.iridescence,this.iridescenceMap=t.iridescenceMap,this.iridescenceIOR=t.iridescenceIOR,this.iridescenceThicknessRange=[...t.iridescenceThicknessRange],this.iridescenceThicknessMap=t.iridescenceThicknessMap,this.sheen=t.sheen,this.sheenColor.copy(t.sheenColor),this.sheenColorMap=t.sheenColorMap,this.sheenRoughness=t.sheenRoughness,this.sheenRoughnessMap=t.sheenRoughnessMap,this.transmission=t.transmission,this.transmissionMap=t.transmissionMap,this.thickness=t.thickness,this.thicknessMap=t.thicknessMap,this.attenuationDistance=t.attenuationDistance,this.attenuationColor.copy(t.attenuationColor),this.specularIntensity=t.specularIntensity,this.specularIntensityMap=t.specularIntensityMap,this.specularColor.copy(t.specularColor),this.specularColorMap=t.specularColorMap,this}}class j0 extends Ts{constructor(t){super(),this.isMeshNormalMaterial=!0,this.type="MeshNormalMaterial",this.bumpMap=null,this.bumpScale=1,this.normalMap=null,this.normalMapType=0,this.normalScale=new bt(1,1),this.displacementMap=null,this.displacementScale=1,this.displacementBias=0,this.wireframe=!1,this.wireframeLinewidth=1,this.flatShading=!1,this.setValues(t)}copy(t){return super.copy(t),this.bumpMap=t.bumpMap,this.bumpScale=t.bumpScale,this.normalMap=t.normalMap,this.normalMapType=t.normalMapType,this.normalScale.copy(t.normalScale),this.displacementMap=t.displacementMap,this.displacementScale=t.displacementScale,this.displacementBias=t.displacementBias,this.wireframe=t.wireframe,this.wireframeLinewidth=t.wireframeLinewidth,this.flatShading=t.flatShading,this}}class J0 extends Ts{constructor(t){super(),this.isMeshDepthMaterial=!0,this.type="MeshDepthMaterial",this.depthPacking=3200,this.map=null,this.alphaMap=null,this.displacementMap=null,this.displacementScale=1,this.displacementBias=0,this.wireframe=!1,this.wireframeLinewidth=1,this.setValues(t)}copy(t){return super.copy(t),this.depthPacking=t.depthPacking,this.map=t.map,this.alphaMap=t.alphaMap,this.displacementMap=t.displacementMap,this.displacementScale=t.displacementScale,this.displacementBias=t.displacementBias,this.wireframe=t.wireframe,this.wireframeLinewidth=t.wireframeLinewidth,this}}class tp extends Ts{constructor(t){super(),this.isMeshDistanceMaterial=!0,this.type="MeshDistanceMaterial",this.map=null,this.alphaMap=null,this.displacementMap=null,this.displacementScale=1,this.displacementBias=0,this.setValues(t)}copy(t){return super.copy(t),this.map=t.map,this.alphaMap=t.alphaMap,this.displacementMap=t.displacementMap,this.displacementScale=t.displacementScale,this.displacementBias=t.displacementBias,this}}class Bc extends ke{constructor(t,e=1){super(),this.isLight=!0,this.type="Light",this.color=new zt(t),this.intensity=e}dispose(){}copy(t,e){return super.copy(t,e),this.color.copy(t.color),this.intensity=t.intensity,this}toJSON(t){const e=super.toJSON(t);return e.object.color=this.color.getHex(),e.object.intensity=this.intensity,this.groundColor!==void 0&&(e.object.groundColor=this.groundColor.getHex()),this.distance!==void 0&&(e.object.distance=this.distance),this.angle!==void 0&&(e.object.angle=this.angle),this.decay!==void 0&&(e.object.decay=this.decay),this.penumbra!==void 0&&(e.object.penumbra=this.penumbra),this.shadow!==void 0&&(e.object.shadow=this.shadow.toJSON()),this.target!==void 0&&(e.object.target=this.target.uuid),e}}class Tx extends Bc{constructor(t,e,n){super(t,n),this.isHemisphereLight=!0,this.type="HemisphereLight",this.position.copy(ke.DEFAULT_UP),this.updateMatrix(),this.groundColor=new zt(e)}copy(t,e){return super.copy(t,e),this.groundColor.copy(t.groundColor),this}}const pl=new Nt,_d=new D,vd=new D;class Eu{constructor(t){this.camera=t,this.intensity=1,this.bias=0,this.normalBias=0,this.radius=1,this.blurSamples=8,this.mapSize=new bt(512,512),this.map=null,this.mapPass=null,this.matrix=new Nt,this.autoUpdate=!0,this.needsUpdate=!1,this._frustum=new vu,this._frameExtents=new bt(1,1),this._viewportCount=1,this._viewports=[new be(0,0,1,1)]}getViewportCount(){return this._viewportCount}getFrustum(){return this._frustum}updateMatrices(t){const e=this.camera,n=this.matrix;_d.setFromMatrixPosition(t.matrixWorld),e.position.copy(_d),vd.setFromMatrixPosition(t.target.matrixWorld),e.lookAt(vd),e.updateMatrixWorld(),pl.multiplyMatrices(e.projectionMatrix,e.matrixWorldInverse),this._frustum.setFromProjectionMatrix(pl),n.set(.5,0,0,.5,0,.5,0,.5,0,0,.5,.5,0,0,0,1),n.multiply(pl)}getViewport(t){return this._viewports[t]}getFrameExtents(){return this._frameExtents}dispose(){this.map&&this.map.dispose(),this.mapPass&&this.mapPass.dispose()}copy(t){return this.camera=t.camera.clone(),this.intensity=t.intensity,this.bias=t.bias,this.radius=t.radius,this.mapSize.copy(t.mapSize),this}clone(){return new this.constructor().copy(this)}toJSON(){const t={};return this.intensity!==1&&(t.intensity=this.intensity),this.bias!==0&&(t.bias=this.bias),this.normalBias!==0&&(t.normalBias=this.normalBias),this.radius!==1&&(t.radius=this.radius),(this.mapSize.x!==512||this.mapSize.y!==512)&&(t.mapSize=this.mapSize.toArray()),t.camera=this.camera.toJSON(!1).object,delete t.camera.matrix,t}}class ep extends Eu{constructor(){super(new ci(50,1,.5,500)),this.isSpotLightShadow=!0,this.focus=1}updateMatrices(t){const e=this.camera,n=cr*2*t.angle*this.focus,s=this.mapSize.width/this.mapSize.height,o=t.distance||e.far;(n!==e.fov||s!==e.aspect||o!==e.far)&&(e.fov=n,e.aspect=s,e.far=o,e.updateProjectionMatrix()),super.updateMatrices(t)}copy(t){return super.copy(t),this.focus=t.focus,this}}class Ex extends Bc{constructor(t,e,n=0,s=Math.PI/3,o=0,a=2){super(t,e),this.isSpotLight=!0,this.type="SpotLight",this.position.copy(ke.DEFAULT_UP),this.updateMatrix(),this.target=new ke,this.distance=n,this.angle=s,this.penumbra=o,this.decay=a,this.map=null,this.shadow=new ep}get power(){return this.intensity*Math.PI}set power(t){this.intensity=t/Math.PI}dispose(){this.shadow.dispose()}copy(t,e){return super.copy(t,e),this.distance=t.distance,this.angle=t.angle,this.penumbra=t.penumbra,this.decay=t.decay,this.target=t.target.clone(),this.shadow=t.shadow.clone(),this}}const xd=new Nt,wr=new D,ml=new D;class np extends Eu{constructor(){super(new ci(90,1,.5,500)),this.isPointLightShadow=!0,this._frameExtents=new bt(4,2),this._viewportCount=6,this._viewports=[new be(2,1,1,1),new be(0,1,1,1),new be(3,1,1,1),new be(1,1,1,1),new be(3,0,1,1),new be(1,0,1,1)],this._cubeDirections=[new D(1,0,0),new D(-1,0,0),new D(0,0,1),new D(0,0,-1),new D(0,1,0),new D(0,-1,0)],this._cubeUps=[new D(0,1,0),new D(0,1,0),new D(0,1,0),new D(0,1,0),new D(0,0,1),new D(0,0,-1)]}updateMatrices(t,e=0){const n=this.camera,s=this.matrix,o=t.distance||n.far;o!==n.far&&(n.far=o,n.updateProjectionMatrix()),wr.setFromMatrixPosition(t.matrixWorld),n.position.copy(wr),ml.copy(n.position),ml.add(this._cubeDirections[e]),n.up.copy(this._cubeUps[e]),n.lookAt(ml),n.updateMatrixWorld(),s.makeTranslation(-wr.x,-wr.y,-wr.z),xd.multiplyMatrices(n.projectionMatrix,n.matrixWorldInverse),this._frustum.setFromProjectionMatrix(xd)}}class ip extends Bc{constructor(t,e,n=0,s=2){super(t,e),this.isPointLight=!0,this.type="PointLight",this.distance=n,this.decay=s,this.shadow=new np}get power(){return this.intensity*4*Math.PI}set power(t){this.intensity=t/(4*Math.PI)}dispose(){this.shadow.dispose()}copy(t,e){return super.copy(t,e),this.distance=t.distance,this.decay=t.decay,this.shadow=t.shadow.clone(),this}}class Au extends jh{constructor(t=-1,e=1,n=1,s=-1,o=.1,a=2e3){super(),this.isOrthographicCamera=!0,this.type="OrthographicCamera",this.zoom=1,this.view=null,this.left=t,this.right=e,this.top=n,this.bottom=s,this.near=o,this.far=a,this.updateProjectionMatrix()}copy(t,e){return super.copy(t,e),this.left=t.left,this.right=t.right,this.top=t.top,this.bottom=t.bottom,this.near=t.near,this.far=t.far,this.zoom=t.zoom,this.view=t.view===null?null:Object.assign({},t.view),this}setViewOffset(t,e,n,s,o,a){this.view===null&&(this.view={enabled:!0,fullWidth:1,fullHeight:1,offsetX:0,offsetY:0,width:1,height:1}),this.view.enabled=!0,this.view.fullWidth=t,this.view.fullHeight=e,this.view.offsetX=n,this.view.offsetY=s,this.view.width=o,this.view.height=a,this.updateProjectionMatrix()}clearViewOffset(){this.view!==null&&(this.view.enabled=!1),this.updateProjectionMatrix()}updateProjectionMatrix(){const t=(this.right-this.left)/(2*this.zoom),e=(this.top-this.bottom)/(2*this.zoom),n=(this.right+this.left)/2,s=(this.top+this.bottom)/2;let o=n-t,a=n+t,r=s+e,c=s-e;if(this.view!==null&&this.view.enabled){const l=(this.right-this.left)/this.view.fullWidth/this.zoom,u=(this.top-this.bottom)/this.view.fullHeight/this.zoom;o+=l*this.view.offsetX,a=o+l*this.view.width,r-=u*this.view.offsetY,c=r-u*this.view.height}this.projectionMatrix.makeOrthographic(o,a,r,c,this.near,this.far,this.coordinateSystem),this.projectionMatrixInverse.copy(this.projectionMatrix).invert()}toJSON(t){const e=super.toJSON(t);return e.object.zoom=this.zoom,e.object.left=this.left,e.object.right=this.right,e.object.top=this.top,e.object.bottom=this.bottom,e.object.near=this.near,e.object.far=this.far,this.view!==null&&(e.object.view=Object.assign({},this.view)),e}}class sp extends Eu{constructor(){super(new Au(-5,5,5,-5,.5,500)),this.isDirectionalLightShadow=!0}}class Ax extends Bc{constructor(t,e){super(t,e),this.isDirectionalLight=!0,this.type="DirectionalLight",this.position.copy(ke.DEFAULT_UP),this.updateMatrix(),this.target=new ke,this.shadow=new sp}dispose(){this.shadow.dispose()}copy(t){return super.copy(t),this.target=t.target.clone(),this.shadow=t.shadow.clone(),this}}class Rx extends dn{constructor(){super(),this.isInstancedBufferGeometry=!0,this.type="InstancedBufferGeometry",this.instanceCount=1/0}copy(t){return super.copy(t),this.instanceCount=t.instanceCount,this}toJSON(){const t=super.toJSON();return t.instanceCount=this.instanceCount,t.isInstancedBufferGeometry=!0,t}}class op extends ci{constructor(t=[]){super(),this.isArrayCamera=!0,this.cameras=t}}class rp{constructor(t=!0){this.autoStart=t,this.startTime=0,this.oldTime=0,this.elapsedTime=0,this.running=!1}start(){this.startTime=Md(),this.oldTime=this.startTime,this.elapsedTime=0,this.running=!0}stop(){this.getElapsedTime(),this.running=!1,this.autoStart=!1}getElapsedTime(){return this.getDelta(),this.elapsedTime}getDelta(){let t=0;if(this.autoStart&&!this.running)return this.start(),0;if(this.running){const e=Md();t=(e-this.oldTime)/1e3,this.oldTime=e,this.elapsedTime+=t}return t}}function Md(){return performance.now()}const Sd=new Nt;class bx{constructor(t,e,n=0,s=1/0){this.ray=new Dc(t,e),this.near=n,this.far=s,this.camera=null,this.layers=new mu,this.params={Mesh:{},Line:{threshold:1},LOD:{},Points:{threshold:1},Sprite:{}}}set(t,e){this.ray.set(t,e)}setFromCamera(t,e){e.isPerspectiveCamera?(this.ray.origin.setFromMatrixPosition(e.matrixWorld),this.ray.direction.set(t.x,t.y,.5).unproject(e).sub(this.ray.origin).normalize(),this.camera=e):e.isOrthographicCamera?(this.ray.origin.set(t.x,t.y,(e.near+e.far)/(e.near-e.far)).unproject(e),this.ray.direction.set(0,0,-1).transformDirection(e.matrixWorld),this.camera=e):console.error("THREE.Raycaster: Unsupported camera type: "+e.type)}setFromXRController(t){return Sd.identity().extractRotation(t.matrixWorld),this.ray.origin.setFromMatrixPosition(t.matrixWorld),this.ray.direction.set(0,0,-1).applyMatrix4(Sd),this}intersectObject(t,e=!0,n=[]){return ou(t,this,n,e),n.sort(yd),n}intersectObjects(t,e=!0,n=[]){for(let s=0,o=t.length;s<o;s++)ou(t[s],this,n,e);return n.sort(yd),n}}function yd(i,t){return i.distance-t.distance}function ou(i,t,e,n){let s=!0;if(i.layers.test(t.layers)&&i.raycast(t,e)===!1&&(s=!1),s===!0&&n===!0){const o=i.children;for(let a=0,r=o.length;a<r;a++)ou(o[a],t,e,!0)}}function Td(i,t,e,n){const s=ap(n);switch(e){case 1021:return i*t;case 1024:return i*t;case 1025:return i*t*2;case 1028:return i*t/s.components*s.byteLength;case 1029:return i*t/s.components*s.byteLength;case 1030:return i*t*2/s.components*s.byteLength;case 1031:return i*t*2/s.components*s.byteLength;case 1022:return i*t*3/s.components*s.byteLength;case 1023:return i*t*4/s.components*s.byteLength;case 1033:return i*t*4/s.components*s.byteLength;case 33776:case 33777:return Math.floor((i+3)/4)*Math.floor((t+3)/4)*8;case 33778:case 33779:return Math.floor((i+3)/4)*Math.floor((t+3)/4)*16;case 35841:case 35843:return Math.max(i,16)*Math.max(t,8)/4;case 35840:case 35842:return Math.max(i,8)*Math.max(t,8)/2;case 36196:case 37492:return Math.floor((i+3)/4)*Math.floor((t+3)/4)*8;case 37496:return Math.floor((i+3)/4)*Math.floor((t+3)/4)*16;case 37808:return Math.floor((i+3)/4)*Math.floor((t+3)/4)*16;case 37809:return Math.floor((i+4)/5)*Math.floor((t+3)/4)*16;case 37810:return Math.floor((i+4)/5)*Math.floor((t+4)/5)*16;case 37811:return Math.floor((i+5)/6)*Math.floor((t+4)/5)*16;case 37812:return Math.floor((i+5)/6)*Math.floor((t+5)/6)*16;case 37813:return Math.floor((i+7)/8)*Math.floor((t+4)/5)*16;case 37814:return Math.floor((i+7)/8)*Math.floor((t+5)/6)*16;case 37815:return Math.floor((i+7)/8)*Math.floor((t+7)/8)*16;case 37816:return Math.floor((i+9)/10)*Math.floor((t+4)/5)*16;case 37817:return Math.floor((i+9)/10)*Math.floor((t+5)/6)*16;case 37818:return Math.floor((i+9)/10)*Math.floor((t+7)/8)*16;case 37819:return Math.floor((i+9)/10)*Math.floor((t+9)/10)*16;case 37820:return Math.floor((i+11)/12)*Math.floor((t+9)/10)*16;case 37821:return Math.floor((i+11)/12)*Math.floor((t+11)/12)*16;case 36492:case 36494:case 36495:return Math.ceil(i/4)*Math.ceil(t/4)*16;case 36283:case 36284:return Math.ceil(i/4)*Math.ceil(t/4)*8;case 36285:case 36286:return Math.ceil(i/4)*Math.ceil(t/4)*16}throw new Error(`Unable to determine texture byte length for ${e} format.`)}function ap(i){switch(i){case 1009:case 1010:return{byteLength:1,components:1};case 1012:case 1011:case 1016:return{byteLength:2,components:1};case 1017:case 1018:return{byteLength:2,components:4};case 1014:case 1013:case 1015:return{byteLength:4,components:1};case 35902:return{byteLength:4,components:3}}throw new Error(`Unknown texture type ${i}.`)}typeof __THREE_DEVTOOLS__<"u"&&__THREE_DEVTOOLS__.dispatchEvent(new CustomEvent("register",{detail:{revision:"172"}}));typeof window<"u"&&(window.__THREE__?console.warn("WARNING: Multiple instances of Three.js being imported."):window.__THREE__="172");/**
 * @license
 * Copyright 2010-2024 Three.js Authors
 * SPDX-License-Identifier: MIT
 */function df(){let i=null,t=!1,e=null,n=null;function s(o,a){e(o,a),n=i.requestAnimationFrame(s)}return{start:function(){t!==!0&&e!==null&&(n=i.requestAnimationFrame(s),t=!0)},stop:function(){i.cancelAnimationFrame(n),t=!1},setAnimationLoop:function(o){e=o},setContext:function(o){i=o}}}function cp(i){const t=new WeakMap;function e(r,c){const l=r.array,u=r.usage,d=l.byteLength,f=i.createBuffer();i.bindBuffer(c,f),i.bufferData(c,l,u),r.onUploadCallback();let h;if(l instanceof Float32Array)h=i.FLOAT;else if(l instanceof Uint16Array)r.isFloat16BufferAttribute?h=i.HALF_FLOAT:h=i.UNSIGNED_SHORT;else if(l instanceof Int16Array)h=i.SHORT;else if(l instanceof Uint32Array)h=i.UNSIGNED_INT;else if(l instanceof Int32Array)h=i.INT;else if(l instanceof Int8Array)h=i.BYTE;else if(l instanceof Uint8Array)h=i.UNSIGNED_BYTE;else if(l instanceof Uint8ClampedArray)h=i.UNSIGNED_BYTE;else throw new Error("THREE.WebGLAttributes: Unsupported buffer data format: "+l);return{buffer:f,type:h,bytesPerElement:l.BYTES_PER_ELEMENT,version:r.version,size:d}}function n(r,c,l){const u=c.array,d=c.updateRanges;if(i.bindBuffer(l,r),d.length===0)i.bufferSubData(l,0,u);else{d.sort((h,p)=>h.start-p.start);let f=0;for(let h=1;h<d.length;h++){const p=d[f],_=d[h];_.start<=p.start+p.count+1?p.count=Math.max(p.count,_.start+_.count-p.start):(++f,d[f]=_)}d.length=f+1;for(let h=0,p=d.length;h<p;h++){const _=d[h];i.bufferSubData(l,_.start*u.BYTES_PER_ELEMENT,u,_.start,_.count)}c.clearUpdateRanges()}c.onUploadCallback()}function s(r){return r.isInterleavedBufferAttribute&&(r=r.data),t.get(r)}function o(r){r.isInterleavedBufferAttribute&&(r=r.data);const c=t.get(r);c&&(i.deleteBuffer(c.buffer),t.delete(r))}function a(r,c){if(r.isInterleavedBufferAttribute&&(r=r.data),r.isGLBufferAttribute){const u=t.get(r);(!u||u.version<r.version)&&t.set(r,{buffer:r.buffer,type:r.type,bytesPerElement:r.elementSize,version:r.version});return}const l=t.get(r);if(l===void 0)t.set(r,e(r,c));else if(l.version<r.version){if(l.size!==r.array.byteLength)throw new Error("THREE.WebGLAttributes: The size of the buffer attribute's array buffer does not match the original size. Resizing buffer attributes is not supported.");n(l.buffer,r,c),l.version=r.version}}return{get:s,remove:o,update:a}}var lp=`#ifdef USE_ALPHAHASH
	if ( diffuseColor.a < getAlphaHashThreshold( vPosition ) ) discard;
#endif`,up=`#ifdef USE_ALPHAHASH
	const float ALPHA_HASH_SCALE = 0.05;
	float hash2D( vec2 value ) {
		return fract( 1.0e4 * sin( 17.0 * value.x + 0.1 * value.y ) * ( 0.1 + abs( sin( 13.0 * value.y + value.x ) ) ) );
	}
	float hash3D( vec3 value ) {
		return hash2D( vec2( hash2D( value.xy ), value.z ) );
	}
	float getAlphaHashThreshold( vec3 position ) {
		float maxDeriv = max(
			length( dFdx( position.xyz ) ),
			length( dFdy( position.xyz ) )
		);
		float pixScale = 1.0 / ( ALPHA_HASH_SCALE * maxDeriv );
		vec2 pixScales = vec2(
			exp2( floor( log2( pixScale ) ) ),
			exp2( ceil( log2( pixScale ) ) )
		);
		vec2 alpha = vec2(
			hash3D( floor( pixScales.x * position.xyz ) ),
			hash3D( floor( pixScales.y * position.xyz ) )
		);
		float lerpFactor = fract( log2( pixScale ) );
		float x = ( 1.0 - lerpFactor ) * alpha.x + lerpFactor * alpha.y;
		float a = min( lerpFactor, 1.0 - lerpFactor );
		vec3 cases = vec3(
			x * x / ( 2.0 * a * ( 1.0 - a ) ),
			( x - 0.5 * a ) / ( 1.0 - a ),
			1.0 - ( ( 1.0 - x ) * ( 1.0 - x ) / ( 2.0 * a * ( 1.0 - a ) ) )
		);
		float threshold = ( x < ( 1.0 - a ) )
			? ( ( x < a ) ? cases.x : cases.y )
			: cases.z;
		return clamp( threshold , 1.0e-6, 1.0 );
	}
#endif`,dp=`#ifdef USE_ALPHAMAP
	diffuseColor.a *= texture2D( alphaMap, vAlphaMapUv ).g;
#endif`,hp=`#ifdef USE_ALPHAMAP
	uniform sampler2D alphaMap;
#endif`,fp=`#ifdef USE_ALPHATEST
	#ifdef ALPHA_TO_COVERAGE
	diffuseColor.a = smoothstep( alphaTest, alphaTest + fwidth( diffuseColor.a ), diffuseColor.a );
	if ( diffuseColor.a == 0.0 ) discard;
	#else
	if ( diffuseColor.a < alphaTest ) discard;
	#endif
#endif`,pp=`#ifdef USE_ALPHATEST
	uniform float alphaTest;
#endif`,mp=`#ifdef USE_AOMAP
	float ambientOcclusion = ( texture2D( aoMap, vAoMapUv ).r - 1.0 ) * aoMapIntensity + 1.0;
	reflectedLight.indirectDiffuse *= ambientOcclusion;
	#if defined( USE_CLEARCOAT ) 
		clearcoatSpecularIndirect *= ambientOcclusion;
	#endif
	#if defined( USE_SHEEN ) 
		sheenSpecularIndirect *= ambientOcclusion;
	#endif
	#if defined( USE_ENVMAP ) && defined( STANDARD )
		float dotNV = saturate( dot( geometryNormal, geometryViewDir ) );
		reflectedLight.indirectSpecular *= computeSpecularOcclusion( dotNV, ambientOcclusion, material.roughness );
	#endif
#endif`,gp=`#ifdef USE_AOMAP
	uniform sampler2D aoMap;
	uniform float aoMapIntensity;
#endif`,_p=`#ifdef USE_BATCHING
	#if ! defined( GL_ANGLE_multi_draw )
	#define gl_DrawID _gl_DrawID
	uniform int _gl_DrawID;
	#endif
	uniform highp sampler2D batchingTexture;
	uniform highp usampler2D batchingIdTexture;
	mat4 getBatchingMatrix( const in float i ) {
		int size = textureSize( batchingTexture, 0 ).x;
		int j = int( i ) * 4;
		int x = j % size;
		int y = j / size;
		vec4 v1 = texelFetch( batchingTexture, ivec2( x, y ), 0 );
		vec4 v2 = texelFetch( batchingTexture, ivec2( x + 1, y ), 0 );
		vec4 v3 = texelFetch( batchingTexture, ivec2( x + 2, y ), 0 );
		vec4 v4 = texelFetch( batchingTexture, ivec2( x + 3, y ), 0 );
		return mat4( v1, v2, v3, v4 );
	}
	float getIndirectIndex( const in int i ) {
		int size = textureSize( batchingIdTexture, 0 ).x;
		int x = i % size;
		int y = i / size;
		return float( texelFetch( batchingIdTexture, ivec2( x, y ), 0 ).r );
	}
#endif
#ifdef USE_BATCHING_COLOR
	uniform sampler2D batchingColorTexture;
	vec3 getBatchingColor( const in float i ) {
		int size = textureSize( batchingColorTexture, 0 ).x;
		int j = int( i );
		int x = j % size;
		int y = j / size;
		return texelFetch( batchingColorTexture, ivec2( x, y ), 0 ).rgb;
	}
#endif`,vp=`#ifdef USE_BATCHING
	mat4 batchingMatrix = getBatchingMatrix( getIndirectIndex( gl_DrawID ) );
#endif`,xp=`vec3 transformed = vec3( position );
#ifdef USE_ALPHAHASH
	vPosition = vec3( position );
#endif`,Mp=`vec3 objectNormal = vec3( normal );
#ifdef USE_TANGENT
	vec3 objectTangent = vec3( tangent.xyz );
#endif`,Sp=`float G_BlinnPhong_Implicit( ) {
	return 0.25;
}
float D_BlinnPhong( const in float shininess, const in float dotNH ) {
	return RECIPROCAL_PI * ( shininess * 0.5 + 1.0 ) * pow( dotNH, shininess );
}
vec3 BRDF_BlinnPhong( const in vec3 lightDir, const in vec3 viewDir, const in vec3 normal, const in vec3 specularColor, const in float shininess ) {
	vec3 halfDir = normalize( lightDir + viewDir );
	float dotNH = saturate( dot( normal, halfDir ) );
	float dotVH = saturate( dot( viewDir, halfDir ) );
	vec3 F = F_Schlick( specularColor, 1.0, dotVH );
	float G = G_BlinnPhong_Implicit( );
	float D = D_BlinnPhong( shininess, dotNH );
	return F * ( G * D );
} // validated`,yp=`#ifdef USE_IRIDESCENCE
	const mat3 XYZ_TO_REC709 = mat3(
		 3.2404542, -0.9692660,  0.0556434,
		-1.5371385,  1.8760108, -0.2040259,
		-0.4985314,  0.0415560,  1.0572252
	);
	vec3 Fresnel0ToIor( vec3 fresnel0 ) {
		vec3 sqrtF0 = sqrt( fresnel0 );
		return ( vec3( 1.0 ) + sqrtF0 ) / ( vec3( 1.0 ) - sqrtF0 );
	}
	vec3 IorToFresnel0( vec3 transmittedIor, float incidentIor ) {
		return pow2( ( transmittedIor - vec3( incidentIor ) ) / ( transmittedIor + vec3( incidentIor ) ) );
	}
	float IorToFresnel0( float transmittedIor, float incidentIor ) {
		return pow2( ( transmittedIor - incidentIor ) / ( transmittedIor + incidentIor ));
	}
	vec3 evalSensitivity( float OPD, vec3 shift ) {
		float phase = 2.0 * PI * OPD * 1.0e-9;
		vec3 val = vec3( 5.4856e-13, 4.4201e-13, 5.2481e-13 );
		vec3 pos = vec3( 1.6810e+06, 1.7953e+06, 2.2084e+06 );
		vec3 var = vec3( 4.3278e+09, 9.3046e+09, 6.6121e+09 );
		vec3 xyz = val * sqrt( 2.0 * PI * var ) * cos( pos * phase + shift ) * exp( - pow2( phase ) * var );
		xyz.x += 9.7470e-14 * sqrt( 2.0 * PI * 4.5282e+09 ) * cos( 2.2399e+06 * phase + shift[ 0 ] ) * exp( - 4.5282e+09 * pow2( phase ) );
		xyz /= 1.0685e-7;
		vec3 rgb = XYZ_TO_REC709 * xyz;
		return rgb;
	}
	vec3 evalIridescence( float outsideIOR, float eta2, float cosTheta1, float thinFilmThickness, vec3 baseF0 ) {
		vec3 I;
		float iridescenceIOR = mix( outsideIOR, eta2, smoothstep( 0.0, 0.03, thinFilmThickness ) );
		float sinTheta2Sq = pow2( outsideIOR / iridescenceIOR ) * ( 1.0 - pow2( cosTheta1 ) );
		float cosTheta2Sq = 1.0 - sinTheta2Sq;
		if ( cosTheta2Sq < 0.0 ) {
			return vec3( 1.0 );
		}
		float cosTheta2 = sqrt( cosTheta2Sq );
		float R0 = IorToFresnel0( iridescenceIOR, outsideIOR );
		float R12 = F_Schlick( R0, 1.0, cosTheta1 );
		float T121 = 1.0 - R12;
		float phi12 = 0.0;
		if ( iridescenceIOR < outsideIOR ) phi12 = PI;
		float phi21 = PI - phi12;
		vec3 baseIOR = Fresnel0ToIor( clamp( baseF0, 0.0, 0.9999 ) );		vec3 R1 = IorToFresnel0( baseIOR, iridescenceIOR );
		vec3 R23 = F_Schlick( R1, 1.0, cosTheta2 );
		vec3 phi23 = vec3( 0.0 );
		if ( baseIOR[ 0 ] < iridescenceIOR ) phi23[ 0 ] = PI;
		if ( baseIOR[ 1 ] < iridescenceIOR ) phi23[ 1 ] = PI;
		if ( baseIOR[ 2 ] < iridescenceIOR ) phi23[ 2 ] = PI;
		float OPD = 2.0 * iridescenceIOR * thinFilmThickness * cosTheta2;
		vec3 phi = vec3( phi21 ) + phi23;
		vec3 R123 = clamp( R12 * R23, 1e-5, 0.9999 );
		vec3 r123 = sqrt( R123 );
		vec3 Rs = pow2( T121 ) * R23 / ( vec3( 1.0 ) - R123 );
		vec3 C0 = R12 + Rs;
		I = C0;
		vec3 Cm = Rs - T121;
		for ( int m = 1; m <= 2; ++ m ) {
			Cm *= r123;
			vec3 Sm = 2.0 * evalSensitivity( float( m ) * OPD, float( m ) * phi );
			I += Cm * Sm;
		}
		return max( I, vec3( 0.0 ) );
	}
#endif`,Tp=`#ifdef USE_BUMPMAP
	uniform sampler2D bumpMap;
	uniform float bumpScale;
	vec2 dHdxy_fwd() {
		vec2 dSTdx = dFdx( vBumpMapUv );
		vec2 dSTdy = dFdy( vBumpMapUv );
		float Hll = bumpScale * texture2D( bumpMap, vBumpMapUv ).x;
		float dBx = bumpScale * texture2D( bumpMap, vBumpMapUv + dSTdx ).x - Hll;
		float dBy = bumpScale * texture2D( bumpMap, vBumpMapUv + dSTdy ).x - Hll;
		return vec2( dBx, dBy );
	}
	vec3 perturbNormalArb( vec3 surf_pos, vec3 surf_norm, vec2 dHdxy, float faceDirection ) {
		vec3 vSigmaX = normalize( dFdx( surf_pos.xyz ) );
		vec3 vSigmaY = normalize( dFdy( surf_pos.xyz ) );
		vec3 vN = surf_norm;
		vec3 R1 = cross( vSigmaY, vN );
		vec3 R2 = cross( vN, vSigmaX );
		float fDet = dot( vSigmaX, R1 ) * faceDirection;
		vec3 vGrad = sign( fDet ) * ( dHdxy.x * R1 + dHdxy.y * R2 );
		return normalize( abs( fDet ) * surf_norm - vGrad );
	}
#endif`,Ep=`#if NUM_CLIPPING_PLANES > 0
	vec4 plane;
	#ifdef ALPHA_TO_COVERAGE
		float distanceToPlane, distanceGradient;
		float clipOpacity = 1.0;
		#pragma unroll_loop_start
		for ( int i = 0; i < UNION_CLIPPING_PLANES; i ++ ) {
			plane = clippingPlanes[ i ];
			distanceToPlane = - dot( vClipPosition, plane.xyz ) + plane.w;
			distanceGradient = fwidth( distanceToPlane ) / 2.0;
			clipOpacity *= smoothstep( - distanceGradient, distanceGradient, distanceToPlane );
			if ( clipOpacity == 0.0 ) discard;
		}
		#pragma unroll_loop_end
		#if UNION_CLIPPING_PLANES < NUM_CLIPPING_PLANES
			float unionClipOpacity = 1.0;
			#pragma unroll_loop_start
			for ( int i = UNION_CLIPPING_PLANES; i < NUM_CLIPPING_PLANES; i ++ ) {
				plane = clippingPlanes[ i ];
				distanceToPlane = - dot( vClipPosition, plane.xyz ) + plane.w;
				distanceGradient = fwidth( distanceToPlane ) / 2.0;
				unionClipOpacity *= 1.0 - smoothstep( - distanceGradient, distanceGradient, distanceToPlane );
			}
			#pragma unroll_loop_end
			clipOpacity *= 1.0 - unionClipOpacity;
		#endif
		diffuseColor.a *= clipOpacity;
		if ( diffuseColor.a == 0.0 ) discard;
	#else
		#pragma unroll_loop_start
		for ( int i = 0; i < UNION_CLIPPING_PLANES; i ++ ) {
			plane = clippingPlanes[ i ];
			if ( dot( vClipPosition, plane.xyz ) > plane.w ) discard;
		}
		#pragma unroll_loop_end
		#if UNION_CLIPPING_PLANES < NUM_CLIPPING_PLANES
			bool clipped = true;
			#pragma unroll_loop_start
			for ( int i = UNION_CLIPPING_PLANES; i < NUM_CLIPPING_PLANES; i ++ ) {
				plane = clippingPlanes[ i ];
				clipped = ( dot( vClipPosition, plane.xyz ) > plane.w ) && clipped;
			}
			#pragma unroll_loop_end
			if ( clipped ) discard;
		#endif
	#endif
#endif`,Ap=`#if NUM_CLIPPING_PLANES > 0
	varying vec3 vClipPosition;
	uniform vec4 clippingPlanes[ NUM_CLIPPING_PLANES ];
#endif`,Rp=`#if NUM_CLIPPING_PLANES > 0
	varying vec3 vClipPosition;
#endif`,bp=`#if NUM_CLIPPING_PLANES > 0
	vClipPosition = - mvPosition.xyz;
#endif`,Cp=`#if defined( USE_COLOR_ALPHA )
	diffuseColor *= vColor;
#elif defined( USE_COLOR )
	diffuseColor.rgb *= vColor;
#endif`,wp=`#if defined( USE_COLOR_ALPHA )
	varying vec4 vColor;
#elif defined( USE_COLOR )
	varying vec3 vColor;
#endif`,Lp=`#if defined( USE_COLOR_ALPHA )
	varying vec4 vColor;
#elif defined( USE_COLOR ) || defined( USE_INSTANCING_COLOR ) || defined( USE_BATCHING_COLOR )
	varying vec3 vColor;
#endif`,Pp=`#if defined( USE_COLOR_ALPHA )
	vColor = vec4( 1.0 );
#elif defined( USE_COLOR ) || defined( USE_INSTANCING_COLOR ) || defined( USE_BATCHING_COLOR )
	vColor = vec3( 1.0 );
#endif
#ifdef USE_COLOR
	vColor *= color;
#endif
#ifdef USE_INSTANCING_COLOR
	vColor.xyz *= instanceColor.xyz;
#endif
#ifdef USE_BATCHING_COLOR
	vec3 batchingColor = getBatchingColor( getIndirectIndex( gl_DrawID ) );
	vColor.xyz *= batchingColor.xyz;
#endif`,Ip=`#define PI 3.141592653589793
#define PI2 6.283185307179586
#define PI_HALF 1.5707963267948966
#define RECIPROCAL_PI 0.3183098861837907
#define RECIPROCAL_PI2 0.15915494309189535
#define EPSILON 1e-6
#ifndef saturate
#define saturate( a ) clamp( a, 0.0, 1.0 )
#endif
#define whiteComplement( a ) ( 1.0 - saturate( a ) )
float pow2( const in float x ) { return x*x; }
vec3 pow2( const in vec3 x ) { return x*x; }
float pow3( const in float x ) { return x*x*x; }
float pow4( const in float x ) { float x2 = x*x; return x2*x2; }
float max3( const in vec3 v ) { return max( max( v.x, v.y ), v.z ); }
float average( const in vec3 v ) { return dot( v, vec3( 0.3333333 ) ); }
highp float rand( const in vec2 uv ) {
	const highp float a = 12.9898, b = 78.233, c = 43758.5453;
	highp float dt = dot( uv.xy, vec2( a,b ) ), sn = mod( dt, PI );
	return fract( sin( sn ) * c );
}
#ifdef HIGH_PRECISION
	float precisionSafeLength( vec3 v ) { return length( v ); }
#else
	float precisionSafeLength( vec3 v ) {
		float maxComponent = max3( abs( v ) );
		return length( v / maxComponent ) * maxComponent;
	}
#endif
struct IncidentLight {
	vec3 color;
	vec3 direction;
	bool visible;
};
struct ReflectedLight {
	vec3 directDiffuse;
	vec3 directSpecular;
	vec3 indirectDiffuse;
	vec3 indirectSpecular;
};
#ifdef USE_ALPHAHASH
	varying vec3 vPosition;
#endif
vec3 transformDirection( in vec3 dir, in mat4 matrix ) {
	return normalize( ( matrix * vec4( dir, 0.0 ) ).xyz );
}
vec3 inverseTransformDirection( in vec3 dir, in mat4 matrix ) {
	return normalize( ( vec4( dir, 0.0 ) * matrix ).xyz );
}
mat3 transposeMat3( const in mat3 m ) {
	mat3 tmp;
	tmp[ 0 ] = vec3( m[ 0 ].x, m[ 1 ].x, m[ 2 ].x );
	tmp[ 1 ] = vec3( m[ 0 ].y, m[ 1 ].y, m[ 2 ].y );
	tmp[ 2 ] = vec3( m[ 0 ].z, m[ 1 ].z, m[ 2 ].z );
	return tmp;
}
bool isPerspectiveMatrix( mat4 m ) {
	return m[ 2 ][ 3 ] == - 1.0;
}
vec2 equirectUv( in vec3 dir ) {
	float u = atan( dir.z, dir.x ) * RECIPROCAL_PI2 + 0.5;
	float v = asin( clamp( dir.y, - 1.0, 1.0 ) ) * RECIPROCAL_PI + 0.5;
	return vec2( u, v );
}
vec3 BRDF_Lambert( const in vec3 diffuseColor ) {
	return RECIPROCAL_PI * diffuseColor;
}
vec3 F_Schlick( const in vec3 f0, const in float f90, const in float dotVH ) {
	float fresnel = exp2( ( - 5.55473 * dotVH - 6.98316 ) * dotVH );
	return f0 * ( 1.0 - fresnel ) + ( f90 * fresnel );
}
float F_Schlick( const in float f0, const in float f90, const in float dotVH ) {
	float fresnel = exp2( ( - 5.55473 * dotVH - 6.98316 ) * dotVH );
	return f0 * ( 1.0 - fresnel ) + ( f90 * fresnel );
} // validated`,Dp=`#ifdef ENVMAP_TYPE_CUBE_UV
	#define cubeUV_minMipLevel 4.0
	#define cubeUV_minTileSize 16.0
	float getFace( vec3 direction ) {
		vec3 absDirection = abs( direction );
		float face = - 1.0;
		if ( absDirection.x > absDirection.z ) {
			if ( absDirection.x > absDirection.y )
				face = direction.x > 0.0 ? 0.0 : 3.0;
			else
				face = direction.y > 0.0 ? 1.0 : 4.0;
		} else {
			if ( absDirection.z > absDirection.y )
				face = direction.z > 0.0 ? 2.0 : 5.0;
			else
				face = direction.y > 0.0 ? 1.0 : 4.0;
		}
		return face;
	}
	vec2 getUV( vec3 direction, float face ) {
		vec2 uv;
		if ( face == 0.0 ) {
			uv = vec2( direction.z, direction.y ) / abs( direction.x );
		} else if ( face == 1.0 ) {
			uv = vec2( - direction.x, - direction.z ) / abs( direction.y );
		} else if ( face == 2.0 ) {
			uv = vec2( - direction.x, direction.y ) / abs( direction.z );
		} else if ( face == 3.0 ) {
			uv = vec2( - direction.z, direction.y ) / abs( direction.x );
		} else if ( face == 4.0 ) {
			uv = vec2( - direction.x, direction.z ) / abs( direction.y );
		} else {
			uv = vec2( direction.x, direction.y ) / abs( direction.z );
		}
		return 0.5 * ( uv + 1.0 );
	}
	vec3 bilinearCubeUV( sampler2D envMap, vec3 direction, float mipInt ) {
		float face = getFace( direction );
		float filterInt = max( cubeUV_minMipLevel - mipInt, 0.0 );
		mipInt = max( mipInt, cubeUV_minMipLevel );
		float faceSize = exp2( mipInt );
		highp vec2 uv = getUV( direction, face ) * ( faceSize - 2.0 ) + 1.0;
		if ( face > 2.0 ) {
			uv.y += faceSize;
			face -= 3.0;
		}
		uv.x += face * faceSize;
		uv.x += filterInt * 3.0 * cubeUV_minTileSize;
		uv.y += 4.0 * ( exp2( CUBEUV_MAX_MIP ) - faceSize );
		uv.x *= CUBEUV_TEXEL_WIDTH;
		uv.y *= CUBEUV_TEXEL_HEIGHT;
		#ifdef texture2DGradEXT
			return texture2DGradEXT( envMap, uv, vec2( 0.0 ), vec2( 0.0 ) ).rgb;
		#else
			return texture2D( envMap, uv ).rgb;
		#endif
	}
	#define cubeUV_r0 1.0
	#define cubeUV_m0 - 2.0
	#define cubeUV_r1 0.8
	#define cubeUV_m1 - 1.0
	#define cubeUV_r4 0.4
	#define cubeUV_m4 2.0
	#define cubeUV_r5 0.305
	#define cubeUV_m5 3.0
	#define cubeUV_r6 0.21
	#define cubeUV_m6 4.0
	float roughnessToMip( float roughness ) {
		float mip = 0.0;
		if ( roughness >= cubeUV_r1 ) {
			mip = ( cubeUV_r0 - roughness ) * ( cubeUV_m1 - cubeUV_m0 ) / ( cubeUV_r0 - cubeUV_r1 ) + cubeUV_m0;
		} else if ( roughness >= cubeUV_r4 ) {
			mip = ( cubeUV_r1 - roughness ) * ( cubeUV_m4 - cubeUV_m1 ) / ( cubeUV_r1 - cubeUV_r4 ) + cubeUV_m1;
		} else if ( roughness >= cubeUV_r5 ) {
			mip = ( cubeUV_r4 - roughness ) * ( cubeUV_m5 - cubeUV_m4 ) / ( cubeUV_r4 - cubeUV_r5 ) + cubeUV_m4;
		} else if ( roughness >= cubeUV_r6 ) {
			mip = ( cubeUV_r5 - roughness ) * ( cubeUV_m6 - cubeUV_m5 ) / ( cubeUV_r5 - cubeUV_r6 ) + cubeUV_m5;
		} else {
			mip = - 2.0 * log2( 1.16 * roughness );		}
		return mip;
	}
	vec4 textureCubeUV( sampler2D envMap, vec3 sampleDir, float roughness ) {
		float mip = clamp( roughnessToMip( roughness ), cubeUV_m0, CUBEUV_MAX_MIP );
		float mipF = fract( mip );
		float mipInt = floor( mip );
		vec3 color0 = bilinearCubeUV( envMap, sampleDir, mipInt );
		if ( mipF == 0.0 ) {
			return vec4( color0, 1.0 );
		} else {
			vec3 color1 = bilinearCubeUV( envMap, sampleDir, mipInt + 1.0 );
			return vec4( mix( color0, color1, mipF ), 1.0 );
		}
	}
#endif`,Up=`vec3 transformedNormal = objectNormal;
#ifdef USE_TANGENT
	vec3 transformedTangent = objectTangent;
#endif
#ifdef USE_BATCHING
	mat3 bm = mat3( batchingMatrix );
	transformedNormal /= vec3( dot( bm[ 0 ], bm[ 0 ] ), dot( bm[ 1 ], bm[ 1 ] ), dot( bm[ 2 ], bm[ 2 ] ) );
	transformedNormal = bm * transformedNormal;
	#ifdef USE_TANGENT
		transformedTangent = bm * transformedTangent;
	#endif
#endif
#ifdef USE_INSTANCING
	mat3 im = mat3( instanceMatrix );
	transformedNormal /= vec3( dot( im[ 0 ], im[ 0 ] ), dot( im[ 1 ], im[ 1 ] ), dot( im[ 2 ], im[ 2 ] ) );
	transformedNormal = im * transformedNormal;
	#ifdef USE_TANGENT
		transformedTangent = im * transformedTangent;
	#endif
#endif
transformedNormal = normalMatrix * transformedNormal;
#ifdef FLIP_SIDED
	transformedNormal = - transformedNormal;
#endif
#ifdef USE_TANGENT
	transformedTangent = ( modelViewMatrix * vec4( transformedTangent, 0.0 ) ).xyz;
	#ifdef FLIP_SIDED
		transformedTangent = - transformedTangent;
	#endif
#endif`,Bp=`#ifdef USE_DISPLACEMENTMAP
	uniform sampler2D displacementMap;
	uniform float displacementScale;
	uniform float displacementBias;
#endif`,Np=`#ifdef USE_DISPLACEMENTMAP
	transformed += normalize( objectNormal ) * ( texture2D( displacementMap, vDisplacementMapUv ).x * displacementScale + displacementBias );
#endif`,Fp=`#ifdef USE_EMISSIVEMAP
	vec4 emissiveColor = texture2D( emissiveMap, vEmissiveMapUv );
	#ifdef DECODE_VIDEO_TEXTURE_EMISSIVE
		emissiveColor = sRGBTransferEOTF( emissiveColor );
	#endif
	totalEmissiveRadiance *= emissiveColor.rgb;
#endif`,Gp=`#ifdef USE_EMISSIVEMAP
	uniform sampler2D emissiveMap;
#endif`,Op="gl_FragColor = linearToOutputTexel( gl_FragColor );",zp=`vec4 LinearTransferOETF( in vec4 value ) {
	return value;
}
vec4 sRGBTransferEOTF( in vec4 value ) {
	return vec4( mix( pow( value.rgb * 0.9478672986 + vec3( 0.0521327014 ), vec3( 2.4 ) ), value.rgb * 0.0773993808, vec3( lessThanEqual( value.rgb, vec3( 0.04045 ) ) ) ), value.a );
}
vec4 sRGBTransferOETF( in vec4 value ) {
	return vec4( mix( pow( value.rgb, vec3( 0.41666 ) ) * 1.055 - vec3( 0.055 ), value.rgb * 12.92, vec3( lessThanEqual( value.rgb, vec3( 0.0031308 ) ) ) ), value.a );
}`,Hp=`#ifdef USE_ENVMAP
	#ifdef ENV_WORLDPOS
		vec3 cameraToFrag;
		if ( isOrthographic ) {
			cameraToFrag = normalize( vec3( - viewMatrix[ 0 ][ 2 ], - viewMatrix[ 1 ][ 2 ], - viewMatrix[ 2 ][ 2 ] ) );
		} else {
			cameraToFrag = normalize( vWorldPosition - cameraPosition );
		}
		vec3 worldNormal = inverseTransformDirection( normal, viewMatrix );
		#ifdef ENVMAP_MODE_REFLECTION
			vec3 reflectVec = reflect( cameraToFrag, worldNormal );
		#else
			vec3 reflectVec = refract( cameraToFrag, worldNormal, refractionRatio );
		#endif
	#else
		vec3 reflectVec = vReflect;
	#endif
	#ifdef ENVMAP_TYPE_CUBE
		vec4 envColor = textureCube( envMap, envMapRotation * vec3( flipEnvMap * reflectVec.x, reflectVec.yz ) );
	#else
		vec4 envColor = vec4( 0.0 );
	#endif
	#ifdef ENVMAP_BLENDING_MULTIPLY
		outgoingLight = mix( outgoingLight, outgoingLight * envColor.xyz, specularStrength * reflectivity );
	#elif defined( ENVMAP_BLENDING_MIX )
		outgoingLight = mix( outgoingLight, envColor.xyz, specularStrength * reflectivity );
	#elif defined( ENVMAP_BLENDING_ADD )
		outgoingLight += envColor.xyz * specularStrength * reflectivity;
	#endif
#endif`,kp=`#ifdef USE_ENVMAP
	uniform float envMapIntensity;
	uniform float flipEnvMap;
	uniform mat3 envMapRotation;
	#ifdef ENVMAP_TYPE_CUBE
		uniform samplerCube envMap;
	#else
		uniform sampler2D envMap;
	#endif
	
#endif`,Vp=`#ifdef USE_ENVMAP
	uniform float reflectivity;
	#if defined( USE_BUMPMAP ) || defined( USE_NORMALMAP ) || defined( PHONG ) || defined( LAMBERT )
		#define ENV_WORLDPOS
	#endif
	#ifdef ENV_WORLDPOS
		varying vec3 vWorldPosition;
		uniform float refractionRatio;
	#else
		varying vec3 vReflect;
	#endif
#endif`,Wp=`#ifdef USE_ENVMAP
	#if defined( USE_BUMPMAP ) || defined( USE_NORMALMAP ) || defined( PHONG ) || defined( LAMBERT )
		#define ENV_WORLDPOS
	#endif
	#ifdef ENV_WORLDPOS
		
		varying vec3 vWorldPosition;
	#else
		varying vec3 vReflect;
		uniform float refractionRatio;
	#endif
#endif`,Yp=`#ifdef USE_ENVMAP
	#ifdef ENV_WORLDPOS
		vWorldPosition = worldPosition.xyz;
	#else
		vec3 cameraToVertex;
		if ( isOrthographic ) {
			cameraToVertex = normalize( vec3( - viewMatrix[ 0 ][ 2 ], - viewMatrix[ 1 ][ 2 ], - viewMatrix[ 2 ][ 2 ] ) );
		} else {
			cameraToVertex = normalize( worldPosition.xyz - cameraPosition );
		}
		vec3 worldNormal = inverseTransformDirection( transformedNormal, viewMatrix );
		#ifdef ENVMAP_MODE_REFLECTION
			vReflect = reflect( cameraToVertex, worldNormal );
		#else
			vReflect = refract( cameraToVertex, worldNormal, refractionRatio );
		#endif
	#endif
#endif`,Kp=`#ifdef USE_FOG
	vFogDepth = - mvPosition.z;
#endif`,Xp=`#ifdef USE_FOG
	varying float vFogDepth;
#endif`,qp=`#ifdef USE_FOG
	#ifdef FOG_EXP2
		float fogFactor = 1.0 - exp( - fogDensity * fogDensity * vFogDepth * vFogDepth );
	#else
		float fogFactor = smoothstep( fogNear, fogFar, vFogDepth );
	#endif
	gl_FragColor.rgb = mix( gl_FragColor.rgb, fogColor, fogFactor );
#endif`,$p=`#ifdef USE_FOG
	uniform vec3 fogColor;
	varying float vFogDepth;
	#ifdef FOG_EXP2
		uniform float fogDensity;
	#else
		uniform float fogNear;
		uniform float fogFar;
	#endif
#endif`,Zp=`#ifdef USE_GRADIENTMAP
	uniform sampler2D gradientMap;
#endif
vec3 getGradientIrradiance( vec3 normal, vec3 lightDirection ) {
	float dotNL = dot( normal, lightDirection );
	vec2 coord = vec2( dotNL * 0.5 + 0.5, 0.0 );
	#ifdef USE_GRADIENTMAP
		return vec3( texture2D( gradientMap, coord ).r );
	#else
		vec2 fw = fwidth( coord ) * 0.5;
		return mix( vec3( 0.7 ), vec3( 1.0 ), smoothstep( 0.7 - fw.x, 0.7 + fw.x, coord.x ) );
	#endif
}`,Qp=`#ifdef USE_LIGHTMAP
	uniform sampler2D lightMap;
	uniform float lightMapIntensity;
#endif`,jp=`LambertMaterial material;
material.diffuseColor = diffuseColor.rgb;
material.specularStrength = specularStrength;`,Jp=`varying vec3 vViewPosition;
struct LambertMaterial {
	vec3 diffuseColor;
	float specularStrength;
};
void RE_Direct_Lambert( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in LambertMaterial material, inout ReflectedLight reflectedLight ) {
	float dotNL = saturate( dot( geometryNormal, directLight.direction ) );
	vec3 irradiance = dotNL * directLight.color;
	reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
void RE_IndirectDiffuse_Lambert( const in vec3 irradiance, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in LambertMaterial material, inout ReflectedLight reflectedLight ) {
	reflectedLight.indirectDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
#define RE_Direct				RE_Direct_Lambert
#define RE_IndirectDiffuse		RE_IndirectDiffuse_Lambert`,tm=`uniform bool receiveShadow;
uniform vec3 ambientLightColor;
#if defined( USE_LIGHT_PROBES )
	uniform vec3 lightProbe[ 9 ];
#endif
vec3 shGetIrradianceAt( in vec3 normal, in vec3 shCoefficients[ 9 ] ) {
	float x = normal.x, y = normal.y, z = normal.z;
	vec3 result = shCoefficients[ 0 ] * 0.886227;
	result += shCoefficients[ 1 ] * 2.0 * 0.511664 * y;
	result += shCoefficients[ 2 ] * 2.0 * 0.511664 * z;
	result += shCoefficients[ 3 ] * 2.0 * 0.511664 * x;
	result += shCoefficients[ 4 ] * 2.0 * 0.429043 * x * y;
	result += shCoefficients[ 5 ] * 2.0 * 0.429043 * y * z;
	result += shCoefficients[ 6 ] * ( 0.743125 * z * z - 0.247708 );
	result += shCoefficients[ 7 ] * 2.0 * 0.429043 * x * z;
	result += shCoefficients[ 8 ] * 0.429043 * ( x * x - y * y );
	return result;
}
vec3 getLightProbeIrradiance( const in vec3 lightProbe[ 9 ], const in vec3 normal ) {
	vec3 worldNormal = inverseTransformDirection( normal, viewMatrix );
	vec3 irradiance = shGetIrradianceAt( worldNormal, lightProbe );
	return irradiance;
}
vec3 getAmbientLightIrradiance( const in vec3 ambientLightColor ) {
	vec3 irradiance = ambientLightColor;
	return irradiance;
}
float getDistanceAttenuation( const in float lightDistance, const in float cutoffDistance, const in float decayExponent ) {
	float distanceFalloff = 1.0 / max( pow( lightDistance, decayExponent ), 0.01 );
	if ( cutoffDistance > 0.0 ) {
		distanceFalloff *= pow2( saturate( 1.0 - pow4( lightDistance / cutoffDistance ) ) );
	}
	return distanceFalloff;
}
float getSpotAttenuation( const in float coneCosine, const in float penumbraCosine, const in float angleCosine ) {
	return smoothstep( coneCosine, penumbraCosine, angleCosine );
}
#if NUM_DIR_LIGHTS > 0
	struct DirectionalLight {
		vec3 direction;
		vec3 color;
	};
	uniform DirectionalLight directionalLights[ NUM_DIR_LIGHTS ];
	void getDirectionalLightInfo( const in DirectionalLight directionalLight, out IncidentLight light ) {
		light.color = directionalLight.color;
		light.direction = directionalLight.direction;
		light.visible = true;
	}
#endif
#if NUM_POINT_LIGHTS > 0
	struct PointLight {
		vec3 position;
		vec3 color;
		float distance;
		float decay;
	};
	uniform PointLight pointLights[ NUM_POINT_LIGHTS ];
	void getPointLightInfo( const in PointLight pointLight, const in vec3 geometryPosition, out IncidentLight light ) {
		vec3 lVector = pointLight.position - geometryPosition;
		light.direction = normalize( lVector );
		float lightDistance = length( lVector );
		light.color = pointLight.color;
		light.color *= getDistanceAttenuation( lightDistance, pointLight.distance, pointLight.decay );
		light.visible = ( light.color != vec3( 0.0 ) );
	}
#endif
#if NUM_SPOT_LIGHTS > 0
	struct SpotLight {
		vec3 position;
		vec3 direction;
		vec3 color;
		float distance;
		float decay;
		float coneCos;
		float penumbraCos;
	};
	uniform SpotLight spotLights[ NUM_SPOT_LIGHTS ];
	void getSpotLightInfo( const in SpotLight spotLight, const in vec3 geometryPosition, out IncidentLight light ) {
		vec3 lVector = spotLight.position - geometryPosition;
		light.direction = normalize( lVector );
		float angleCos = dot( light.direction, spotLight.direction );
		float spotAttenuation = getSpotAttenuation( spotLight.coneCos, spotLight.penumbraCos, angleCos );
		if ( spotAttenuation > 0.0 ) {
			float lightDistance = length( lVector );
			light.color = spotLight.color * spotAttenuation;
			light.color *= getDistanceAttenuation( lightDistance, spotLight.distance, spotLight.decay );
			light.visible = ( light.color != vec3( 0.0 ) );
		} else {
			light.color = vec3( 0.0 );
			light.visible = false;
		}
	}
#endif
#if NUM_RECT_AREA_LIGHTS > 0
	struct RectAreaLight {
		vec3 color;
		vec3 position;
		vec3 halfWidth;
		vec3 halfHeight;
	};
	uniform sampler2D ltc_1;	uniform sampler2D ltc_2;
	uniform RectAreaLight rectAreaLights[ NUM_RECT_AREA_LIGHTS ];
#endif
#if NUM_HEMI_LIGHTS > 0
	struct HemisphereLight {
		vec3 direction;
		vec3 skyColor;
		vec3 groundColor;
	};
	uniform HemisphereLight hemisphereLights[ NUM_HEMI_LIGHTS ];
	vec3 getHemisphereLightIrradiance( const in HemisphereLight hemiLight, const in vec3 normal ) {
		float dotNL = dot( normal, hemiLight.direction );
		float hemiDiffuseWeight = 0.5 * dotNL + 0.5;
		vec3 irradiance = mix( hemiLight.groundColor, hemiLight.skyColor, hemiDiffuseWeight );
		return irradiance;
	}
#endif`,em=`#ifdef USE_ENVMAP
	vec3 getIBLIrradiance( const in vec3 normal ) {
		#ifdef ENVMAP_TYPE_CUBE_UV
			vec3 worldNormal = inverseTransformDirection( normal, viewMatrix );
			vec4 envMapColor = textureCubeUV( envMap, envMapRotation * worldNormal, 1.0 );
			return PI * envMapColor.rgb * envMapIntensity;
		#else
			return vec3( 0.0 );
		#endif
	}
	vec3 getIBLRadiance( const in vec3 viewDir, const in vec3 normal, const in float roughness ) {
		#ifdef ENVMAP_TYPE_CUBE_UV
			vec3 reflectVec = reflect( - viewDir, normal );
			reflectVec = normalize( mix( reflectVec, normal, roughness * roughness) );
			reflectVec = inverseTransformDirection( reflectVec, viewMatrix );
			vec4 envMapColor = textureCubeUV( envMap, envMapRotation * reflectVec, roughness );
			return envMapColor.rgb * envMapIntensity;
		#else
			return vec3( 0.0 );
		#endif
	}
	#ifdef USE_ANISOTROPY
		vec3 getIBLAnisotropyRadiance( const in vec3 viewDir, const in vec3 normal, const in float roughness, const in vec3 bitangent, const in float anisotropy ) {
			#ifdef ENVMAP_TYPE_CUBE_UV
				vec3 bentNormal = cross( bitangent, viewDir );
				bentNormal = normalize( cross( bentNormal, bitangent ) );
				bentNormal = normalize( mix( bentNormal, normal, pow2( pow2( 1.0 - anisotropy * ( 1.0 - roughness ) ) ) ) );
				return getIBLRadiance( viewDir, bentNormal, roughness );
			#else
				return vec3( 0.0 );
			#endif
		}
	#endif
#endif`,nm=`ToonMaterial material;
material.diffuseColor = diffuseColor.rgb;`,im=`varying vec3 vViewPosition;
struct ToonMaterial {
	vec3 diffuseColor;
};
void RE_Direct_Toon( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in ToonMaterial material, inout ReflectedLight reflectedLight ) {
	vec3 irradiance = getGradientIrradiance( geometryNormal, directLight.direction ) * directLight.color;
	reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
void RE_IndirectDiffuse_Toon( const in vec3 irradiance, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in ToonMaterial material, inout ReflectedLight reflectedLight ) {
	reflectedLight.indirectDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
#define RE_Direct				RE_Direct_Toon
#define RE_IndirectDiffuse		RE_IndirectDiffuse_Toon`,sm=`BlinnPhongMaterial material;
material.diffuseColor = diffuseColor.rgb;
material.specularColor = specular;
material.specularShininess = shininess;
material.specularStrength = specularStrength;`,om=`varying vec3 vViewPosition;
struct BlinnPhongMaterial {
	vec3 diffuseColor;
	vec3 specularColor;
	float specularShininess;
	float specularStrength;
};
void RE_Direct_BlinnPhong( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in BlinnPhongMaterial material, inout ReflectedLight reflectedLight ) {
	float dotNL = saturate( dot( geometryNormal, directLight.direction ) );
	vec3 irradiance = dotNL * directLight.color;
	reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
	reflectedLight.directSpecular += irradiance * BRDF_BlinnPhong( directLight.direction, geometryViewDir, geometryNormal, material.specularColor, material.specularShininess ) * material.specularStrength;
}
void RE_IndirectDiffuse_BlinnPhong( const in vec3 irradiance, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in BlinnPhongMaterial material, inout ReflectedLight reflectedLight ) {
	reflectedLight.indirectDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
#define RE_Direct				RE_Direct_BlinnPhong
#define RE_IndirectDiffuse		RE_IndirectDiffuse_BlinnPhong`,rm=`PhysicalMaterial material;
material.diffuseColor = diffuseColor.rgb * ( 1.0 - metalnessFactor );
vec3 dxy = max( abs( dFdx( nonPerturbedNormal ) ), abs( dFdy( nonPerturbedNormal ) ) );
float geometryRoughness = max( max( dxy.x, dxy.y ), dxy.z );
material.roughness = max( roughnessFactor, 0.0525 );material.roughness += geometryRoughness;
material.roughness = min( material.roughness, 1.0 );
#ifdef IOR
	material.ior = ior;
	#ifdef USE_SPECULAR
		float specularIntensityFactor = specularIntensity;
		vec3 specularColorFactor = specularColor;
		#ifdef USE_SPECULAR_COLORMAP
			specularColorFactor *= texture2D( specularColorMap, vSpecularColorMapUv ).rgb;
		#endif
		#ifdef USE_SPECULAR_INTENSITYMAP
			specularIntensityFactor *= texture2D( specularIntensityMap, vSpecularIntensityMapUv ).a;
		#endif
		material.specularF90 = mix( specularIntensityFactor, 1.0, metalnessFactor );
	#else
		float specularIntensityFactor = 1.0;
		vec3 specularColorFactor = vec3( 1.0 );
		material.specularF90 = 1.0;
	#endif
	material.specularColor = mix( min( pow2( ( material.ior - 1.0 ) / ( material.ior + 1.0 ) ) * specularColorFactor, vec3( 1.0 ) ) * specularIntensityFactor, diffuseColor.rgb, metalnessFactor );
#else
	material.specularColor = mix( vec3( 0.04 ), diffuseColor.rgb, metalnessFactor );
	material.specularF90 = 1.0;
#endif
#ifdef USE_CLEARCOAT
	material.clearcoat = clearcoat;
	material.clearcoatRoughness = clearcoatRoughness;
	material.clearcoatF0 = vec3( 0.04 );
	material.clearcoatF90 = 1.0;
	#ifdef USE_CLEARCOATMAP
		material.clearcoat *= texture2D( clearcoatMap, vClearcoatMapUv ).x;
	#endif
	#ifdef USE_CLEARCOAT_ROUGHNESSMAP
		material.clearcoatRoughness *= texture2D( clearcoatRoughnessMap, vClearcoatRoughnessMapUv ).y;
	#endif
	material.clearcoat = saturate( material.clearcoat );	material.clearcoatRoughness = max( material.clearcoatRoughness, 0.0525 );
	material.clearcoatRoughness += geometryRoughness;
	material.clearcoatRoughness = min( material.clearcoatRoughness, 1.0 );
#endif
#ifdef USE_DISPERSION
	material.dispersion = dispersion;
#endif
#ifdef USE_IRIDESCENCE
	material.iridescence = iridescence;
	material.iridescenceIOR = iridescenceIOR;
	#ifdef USE_IRIDESCENCEMAP
		material.iridescence *= texture2D( iridescenceMap, vIridescenceMapUv ).r;
	#endif
	#ifdef USE_IRIDESCENCE_THICKNESSMAP
		material.iridescenceThickness = (iridescenceThicknessMaximum - iridescenceThicknessMinimum) * texture2D( iridescenceThicknessMap, vIridescenceThicknessMapUv ).g + iridescenceThicknessMinimum;
	#else
		material.iridescenceThickness = iridescenceThicknessMaximum;
	#endif
#endif
#ifdef USE_SHEEN
	material.sheenColor = sheenColor;
	#ifdef USE_SHEEN_COLORMAP
		material.sheenColor *= texture2D( sheenColorMap, vSheenColorMapUv ).rgb;
	#endif
	material.sheenRoughness = clamp( sheenRoughness, 0.07, 1.0 );
	#ifdef USE_SHEEN_ROUGHNESSMAP
		material.sheenRoughness *= texture2D( sheenRoughnessMap, vSheenRoughnessMapUv ).a;
	#endif
#endif
#ifdef USE_ANISOTROPY
	#ifdef USE_ANISOTROPYMAP
		mat2 anisotropyMat = mat2( anisotropyVector.x, anisotropyVector.y, - anisotropyVector.y, anisotropyVector.x );
		vec3 anisotropyPolar = texture2D( anisotropyMap, vAnisotropyMapUv ).rgb;
		vec2 anisotropyV = anisotropyMat * normalize( 2.0 * anisotropyPolar.rg - vec2( 1.0 ) ) * anisotropyPolar.b;
	#else
		vec2 anisotropyV = anisotropyVector;
	#endif
	material.anisotropy = length( anisotropyV );
	if( material.anisotropy == 0.0 ) {
		anisotropyV = vec2( 1.0, 0.0 );
	} else {
		anisotropyV /= material.anisotropy;
		material.anisotropy = saturate( material.anisotropy );
	}
	material.alphaT = mix( pow2( material.roughness ), 1.0, pow2( material.anisotropy ) );
	material.anisotropyT = tbn[ 0 ] * anisotropyV.x + tbn[ 1 ] * anisotropyV.y;
	material.anisotropyB = tbn[ 1 ] * anisotropyV.x - tbn[ 0 ] * anisotropyV.y;
#endif`,am=`struct PhysicalMaterial {
	vec3 diffuseColor;
	float roughness;
	vec3 specularColor;
	float specularF90;
	float dispersion;
	#ifdef USE_CLEARCOAT
		float clearcoat;
		float clearcoatRoughness;
		vec3 clearcoatF0;
		float clearcoatF90;
	#endif
	#ifdef USE_IRIDESCENCE
		float iridescence;
		float iridescenceIOR;
		float iridescenceThickness;
		vec3 iridescenceFresnel;
		vec3 iridescenceF0;
	#endif
	#ifdef USE_SHEEN
		vec3 sheenColor;
		float sheenRoughness;
	#endif
	#ifdef IOR
		float ior;
	#endif
	#ifdef USE_TRANSMISSION
		float transmission;
		float transmissionAlpha;
		float thickness;
		float attenuationDistance;
		vec3 attenuationColor;
	#endif
	#ifdef USE_ANISOTROPY
		float anisotropy;
		float alphaT;
		vec3 anisotropyT;
		vec3 anisotropyB;
	#endif
};
vec3 clearcoatSpecularDirect = vec3( 0.0 );
vec3 clearcoatSpecularIndirect = vec3( 0.0 );
vec3 sheenSpecularDirect = vec3( 0.0 );
vec3 sheenSpecularIndirect = vec3(0.0 );
vec3 Schlick_to_F0( const in vec3 f, const in float f90, const in float dotVH ) {
    float x = clamp( 1.0 - dotVH, 0.0, 1.0 );
    float x2 = x * x;
    float x5 = clamp( x * x2 * x2, 0.0, 0.9999 );
    return ( f - vec3( f90 ) * x5 ) / ( 1.0 - x5 );
}
float V_GGX_SmithCorrelated( const in float alpha, const in float dotNL, const in float dotNV ) {
	float a2 = pow2( alpha );
	float gv = dotNL * sqrt( a2 + ( 1.0 - a2 ) * pow2( dotNV ) );
	float gl = dotNV * sqrt( a2 + ( 1.0 - a2 ) * pow2( dotNL ) );
	return 0.5 / max( gv + gl, EPSILON );
}
float D_GGX( const in float alpha, const in float dotNH ) {
	float a2 = pow2( alpha );
	float denom = pow2( dotNH ) * ( a2 - 1.0 ) + 1.0;
	return RECIPROCAL_PI * a2 / pow2( denom );
}
#ifdef USE_ANISOTROPY
	float V_GGX_SmithCorrelated_Anisotropic( const in float alphaT, const in float alphaB, const in float dotTV, const in float dotBV, const in float dotTL, const in float dotBL, const in float dotNV, const in float dotNL ) {
		float gv = dotNL * length( vec3( alphaT * dotTV, alphaB * dotBV, dotNV ) );
		float gl = dotNV * length( vec3( alphaT * dotTL, alphaB * dotBL, dotNL ) );
		float v = 0.5 / ( gv + gl );
		return saturate(v);
	}
	float D_GGX_Anisotropic( const in float alphaT, const in float alphaB, const in float dotNH, const in float dotTH, const in float dotBH ) {
		float a2 = alphaT * alphaB;
		highp vec3 v = vec3( alphaB * dotTH, alphaT * dotBH, a2 * dotNH );
		highp float v2 = dot( v, v );
		float w2 = a2 / v2;
		return RECIPROCAL_PI * a2 * pow2 ( w2 );
	}
#endif
#ifdef USE_CLEARCOAT
	vec3 BRDF_GGX_Clearcoat( const in vec3 lightDir, const in vec3 viewDir, const in vec3 normal, const in PhysicalMaterial material) {
		vec3 f0 = material.clearcoatF0;
		float f90 = material.clearcoatF90;
		float roughness = material.clearcoatRoughness;
		float alpha = pow2( roughness );
		vec3 halfDir = normalize( lightDir + viewDir );
		float dotNL = saturate( dot( normal, lightDir ) );
		float dotNV = saturate( dot( normal, viewDir ) );
		float dotNH = saturate( dot( normal, halfDir ) );
		float dotVH = saturate( dot( viewDir, halfDir ) );
		vec3 F = F_Schlick( f0, f90, dotVH );
		float V = V_GGX_SmithCorrelated( alpha, dotNL, dotNV );
		float D = D_GGX( alpha, dotNH );
		return F * ( V * D );
	}
#endif
vec3 BRDF_GGX( const in vec3 lightDir, const in vec3 viewDir, const in vec3 normal, const in PhysicalMaterial material ) {
	vec3 f0 = material.specularColor;
	float f90 = material.specularF90;
	float roughness = material.roughness;
	float alpha = pow2( roughness );
	vec3 halfDir = normalize( lightDir + viewDir );
	float dotNL = saturate( dot( normal, lightDir ) );
	float dotNV = saturate( dot( normal, viewDir ) );
	float dotNH = saturate( dot( normal, halfDir ) );
	float dotVH = saturate( dot( viewDir, halfDir ) );
	vec3 F = F_Schlick( f0, f90, dotVH );
	#ifdef USE_IRIDESCENCE
		F = mix( F, material.iridescenceFresnel, material.iridescence );
	#endif
	#ifdef USE_ANISOTROPY
		float dotTL = dot( material.anisotropyT, lightDir );
		float dotTV = dot( material.anisotropyT, viewDir );
		float dotTH = dot( material.anisotropyT, halfDir );
		float dotBL = dot( material.anisotropyB, lightDir );
		float dotBV = dot( material.anisotropyB, viewDir );
		float dotBH = dot( material.anisotropyB, halfDir );
		float V = V_GGX_SmithCorrelated_Anisotropic( material.alphaT, alpha, dotTV, dotBV, dotTL, dotBL, dotNV, dotNL );
		float D = D_GGX_Anisotropic( material.alphaT, alpha, dotNH, dotTH, dotBH );
	#else
		float V = V_GGX_SmithCorrelated( alpha, dotNL, dotNV );
		float D = D_GGX( alpha, dotNH );
	#endif
	return F * ( V * D );
}
vec2 LTC_Uv( const in vec3 N, const in vec3 V, const in float roughness ) {
	const float LUT_SIZE = 64.0;
	const float LUT_SCALE = ( LUT_SIZE - 1.0 ) / LUT_SIZE;
	const float LUT_BIAS = 0.5 / LUT_SIZE;
	float dotNV = saturate( dot( N, V ) );
	vec2 uv = vec2( roughness, sqrt( 1.0 - dotNV ) );
	uv = uv * LUT_SCALE + LUT_BIAS;
	return uv;
}
float LTC_ClippedSphereFormFactor( const in vec3 f ) {
	float l = length( f );
	return max( ( l * l + f.z ) / ( l + 1.0 ), 0.0 );
}
vec3 LTC_EdgeVectorFormFactor( const in vec3 v1, const in vec3 v2 ) {
	float x = dot( v1, v2 );
	float y = abs( x );
	float a = 0.8543985 + ( 0.4965155 + 0.0145206 * y ) * y;
	float b = 3.4175940 + ( 4.1616724 + y ) * y;
	float v = a / b;
	float theta_sintheta = ( x > 0.0 ) ? v : 0.5 * inversesqrt( max( 1.0 - x * x, 1e-7 ) ) - v;
	return cross( v1, v2 ) * theta_sintheta;
}
vec3 LTC_Evaluate( const in vec3 N, const in vec3 V, const in vec3 P, const in mat3 mInv, const in vec3 rectCoords[ 4 ] ) {
	vec3 v1 = rectCoords[ 1 ] - rectCoords[ 0 ];
	vec3 v2 = rectCoords[ 3 ] - rectCoords[ 0 ];
	vec3 lightNormal = cross( v1, v2 );
	if( dot( lightNormal, P - rectCoords[ 0 ] ) < 0.0 ) return vec3( 0.0 );
	vec3 T1, T2;
	T1 = normalize( V - N * dot( V, N ) );
	T2 = - cross( N, T1 );
	mat3 mat = mInv * transposeMat3( mat3( T1, T2, N ) );
	vec3 coords[ 4 ];
	coords[ 0 ] = mat * ( rectCoords[ 0 ] - P );
	coords[ 1 ] = mat * ( rectCoords[ 1 ] - P );
	coords[ 2 ] = mat * ( rectCoords[ 2 ] - P );
	coords[ 3 ] = mat * ( rectCoords[ 3 ] - P );
	coords[ 0 ] = normalize( coords[ 0 ] );
	coords[ 1 ] = normalize( coords[ 1 ] );
	coords[ 2 ] = normalize( coords[ 2 ] );
	coords[ 3 ] = normalize( coords[ 3 ] );
	vec3 vectorFormFactor = vec3( 0.0 );
	vectorFormFactor += LTC_EdgeVectorFormFactor( coords[ 0 ], coords[ 1 ] );
	vectorFormFactor += LTC_EdgeVectorFormFactor( coords[ 1 ], coords[ 2 ] );
	vectorFormFactor += LTC_EdgeVectorFormFactor( coords[ 2 ], coords[ 3 ] );
	vectorFormFactor += LTC_EdgeVectorFormFactor( coords[ 3 ], coords[ 0 ] );
	float result = LTC_ClippedSphereFormFactor( vectorFormFactor );
	return vec3( result );
}
#if defined( USE_SHEEN )
float D_Charlie( float roughness, float dotNH ) {
	float alpha = pow2( roughness );
	float invAlpha = 1.0 / alpha;
	float cos2h = dotNH * dotNH;
	float sin2h = max( 1.0 - cos2h, 0.0078125 );
	return ( 2.0 + invAlpha ) * pow( sin2h, invAlpha * 0.5 ) / ( 2.0 * PI );
}
float V_Neubelt( float dotNV, float dotNL ) {
	return saturate( 1.0 / ( 4.0 * ( dotNL + dotNV - dotNL * dotNV ) ) );
}
vec3 BRDF_Sheen( const in vec3 lightDir, const in vec3 viewDir, const in vec3 normal, vec3 sheenColor, const in float sheenRoughness ) {
	vec3 halfDir = normalize( lightDir + viewDir );
	float dotNL = saturate( dot( normal, lightDir ) );
	float dotNV = saturate( dot( normal, viewDir ) );
	float dotNH = saturate( dot( normal, halfDir ) );
	float D = D_Charlie( sheenRoughness, dotNH );
	float V = V_Neubelt( dotNV, dotNL );
	return sheenColor * ( D * V );
}
#endif
float IBLSheenBRDF( const in vec3 normal, const in vec3 viewDir, const in float roughness ) {
	float dotNV = saturate( dot( normal, viewDir ) );
	float r2 = roughness * roughness;
	float a = roughness < 0.25 ? -339.2 * r2 + 161.4 * roughness - 25.9 : -8.48 * r2 + 14.3 * roughness - 9.95;
	float b = roughness < 0.25 ? 44.0 * r2 - 23.7 * roughness + 3.26 : 1.97 * r2 - 3.27 * roughness + 0.72;
	float DG = exp( a * dotNV + b ) + ( roughness < 0.25 ? 0.0 : 0.1 * ( roughness - 0.25 ) );
	return saturate( DG * RECIPROCAL_PI );
}
vec2 DFGApprox( const in vec3 normal, const in vec3 viewDir, const in float roughness ) {
	float dotNV = saturate( dot( normal, viewDir ) );
	const vec4 c0 = vec4( - 1, - 0.0275, - 0.572, 0.022 );
	const vec4 c1 = vec4( 1, 0.0425, 1.04, - 0.04 );
	vec4 r = roughness * c0 + c1;
	float a004 = min( r.x * r.x, exp2( - 9.28 * dotNV ) ) * r.x + r.y;
	vec2 fab = vec2( - 1.04, 1.04 ) * a004 + r.zw;
	return fab;
}
vec3 EnvironmentBRDF( const in vec3 normal, const in vec3 viewDir, const in vec3 specularColor, const in float specularF90, const in float roughness ) {
	vec2 fab = DFGApprox( normal, viewDir, roughness );
	return specularColor * fab.x + specularF90 * fab.y;
}
#ifdef USE_IRIDESCENCE
void computeMultiscatteringIridescence( const in vec3 normal, const in vec3 viewDir, const in vec3 specularColor, const in float specularF90, const in float iridescence, const in vec3 iridescenceF0, const in float roughness, inout vec3 singleScatter, inout vec3 multiScatter ) {
#else
void computeMultiscattering( const in vec3 normal, const in vec3 viewDir, const in vec3 specularColor, const in float specularF90, const in float roughness, inout vec3 singleScatter, inout vec3 multiScatter ) {
#endif
	vec2 fab = DFGApprox( normal, viewDir, roughness );
	#ifdef USE_IRIDESCENCE
		vec3 Fr = mix( specularColor, iridescenceF0, iridescence );
	#else
		vec3 Fr = specularColor;
	#endif
	vec3 FssEss = Fr * fab.x + specularF90 * fab.y;
	float Ess = fab.x + fab.y;
	float Ems = 1.0 - Ess;
	vec3 Favg = Fr + ( 1.0 - Fr ) * 0.047619;	vec3 Fms = FssEss * Favg / ( 1.0 - Ems * Favg );
	singleScatter += FssEss;
	multiScatter += Fms * Ems;
}
#if NUM_RECT_AREA_LIGHTS > 0
	void RE_Direct_RectArea_Physical( const in RectAreaLight rectAreaLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
		vec3 normal = geometryNormal;
		vec3 viewDir = geometryViewDir;
		vec3 position = geometryPosition;
		vec3 lightPos = rectAreaLight.position;
		vec3 halfWidth = rectAreaLight.halfWidth;
		vec3 halfHeight = rectAreaLight.halfHeight;
		vec3 lightColor = rectAreaLight.color;
		float roughness = material.roughness;
		vec3 rectCoords[ 4 ];
		rectCoords[ 0 ] = lightPos + halfWidth - halfHeight;		rectCoords[ 1 ] = lightPos - halfWidth - halfHeight;
		rectCoords[ 2 ] = lightPos - halfWidth + halfHeight;
		rectCoords[ 3 ] = lightPos + halfWidth + halfHeight;
		vec2 uv = LTC_Uv( normal, viewDir, roughness );
		vec4 t1 = texture2D( ltc_1, uv );
		vec4 t2 = texture2D( ltc_2, uv );
		mat3 mInv = mat3(
			vec3( t1.x, 0, t1.y ),
			vec3(    0, 1,    0 ),
			vec3( t1.z, 0, t1.w )
		);
		vec3 fresnel = ( material.specularColor * t2.x + ( vec3( 1.0 ) - material.specularColor ) * t2.y );
		reflectedLight.directSpecular += lightColor * fresnel * LTC_Evaluate( normal, viewDir, position, mInv, rectCoords );
		reflectedLight.directDiffuse += lightColor * material.diffuseColor * LTC_Evaluate( normal, viewDir, position, mat3( 1.0 ), rectCoords );
	}
#endif
void RE_Direct_Physical( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
	float dotNL = saturate( dot( geometryNormal, directLight.direction ) );
	vec3 irradiance = dotNL * directLight.color;
	#ifdef USE_CLEARCOAT
		float dotNLcc = saturate( dot( geometryClearcoatNormal, directLight.direction ) );
		vec3 ccIrradiance = dotNLcc * directLight.color;
		clearcoatSpecularDirect += ccIrradiance * BRDF_GGX_Clearcoat( directLight.direction, geometryViewDir, geometryClearcoatNormal, material );
	#endif
	#ifdef USE_SHEEN
		sheenSpecularDirect += irradiance * BRDF_Sheen( directLight.direction, geometryViewDir, geometryNormal, material.sheenColor, material.sheenRoughness );
	#endif
	reflectedLight.directSpecular += irradiance * BRDF_GGX( directLight.direction, geometryViewDir, geometryNormal, material );
	reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
void RE_IndirectDiffuse_Physical( const in vec3 irradiance, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
	reflectedLight.indirectDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );
}
void RE_IndirectSpecular_Physical( const in vec3 radiance, const in vec3 irradiance, const in vec3 clearcoatRadiance, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight) {
	#ifdef USE_CLEARCOAT
		clearcoatSpecularIndirect += clearcoatRadiance * EnvironmentBRDF( geometryClearcoatNormal, geometryViewDir, material.clearcoatF0, material.clearcoatF90, material.clearcoatRoughness );
	#endif
	#ifdef USE_SHEEN
		sheenSpecularIndirect += irradiance * material.sheenColor * IBLSheenBRDF( geometryNormal, geometryViewDir, material.sheenRoughness );
	#endif
	vec3 singleScattering = vec3( 0.0 );
	vec3 multiScattering = vec3( 0.0 );
	vec3 cosineWeightedIrradiance = irradiance * RECIPROCAL_PI;
	#ifdef USE_IRIDESCENCE
		computeMultiscatteringIridescence( geometryNormal, geometryViewDir, material.specularColor, material.specularF90, material.iridescence, material.iridescenceFresnel, material.roughness, singleScattering, multiScattering );
	#else
		computeMultiscattering( geometryNormal, geometryViewDir, material.specularColor, material.specularF90, material.roughness, singleScattering, multiScattering );
	#endif
	vec3 totalScattering = singleScattering + multiScattering;
	vec3 diffuse = material.diffuseColor * ( 1.0 - max( max( totalScattering.r, totalScattering.g ), totalScattering.b ) );
	reflectedLight.indirectSpecular += radiance * singleScattering;
	reflectedLight.indirectSpecular += multiScattering * cosineWeightedIrradiance;
	reflectedLight.indirectDiffuse += diffuse * cosineWeightedIrradiance;
}
#define RE_Direct				RE_Direct_Physical
#define RE_Direct_RectArea		RE_Direct_RectArea_Physical
#define RE_IndirectDiffuse		RE_IndirectDiffuse_Physical
#define RE_IndirectSpecular		RE_IndirectSpecular_Physical
float computeSpecularOcclusion( const in float dotNV, const in float ambientOcclusion, const in float roughness ) {
	return saturate( pow( dotNV + ambientOcclusion, exp2( - 16.0 * roughness - 1.0 ) ) - 1.0 + ambientOcclusion );
}`,cm=`
vec3 geometryPosition = - vViewPosition;
vec3 geometryNormal = normal;
vec3 geometryViewDir = ( isOrthographic ) ? vec3( 0, 0, 1 ) : normalize( vViewPosition );
vec3 geometryClearcoatNormal = vec3( 0.0 );
#ifdef USE_CLEARCOAT
	geometryClearcoatNormal = clearcoatNormal;
#endif
#ifdef USE_IRIDESCENCE
	float dotNVi = saturate( dot( normal, geometryViewDir ) );
	if ( material.iridescenceThickness == 0.0 ) {
		material.iridescence = 0.0;
	} else {
		material.iridescence = saturate( material.iridescence );
	}
	if ( material.iridescence > 0.0 ) {
		material.iridescenceFresnel = evalIridescence( 1.0, material.iridescenceIOR, dotNVi, material.iridescenceThickness, material.specularColor );
		material.iridescenceF0 = Schlick_to_F0( material.iridescenceFresnel, 1.0, dotNVi );
	}
#endif
IncidentLight directLight;
#if ( NUM_POINT_LIGHTS > 0 ) && defined( RE_Direct )
	PointLight pointLight;
	#if defined( USE_SHADOWMAP ) && NUM_POINT_LIGHT_SHADOWS > 0
	PointLightShadow pointLightShadow;
	#endif
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_POINT_LIGHTS; i ++ ) {
		pointLight = pointLights[ i ];
		getPointLightInfo( pointLight, geometryPosition, directLight );
		#if defined( USE_SHADOWMAP ) && ( UNROLLED_LOOP_INDEX < NUM_POINT_LIGHT_SHADOWS )
		pointLightShadow = pointLightShadows[ i ];
		directLight.color *= ( directLight.visible && receiveShadow ) ? getPointShadow( pointShadowMap[ i ], pointLightShadow.shadowMapSize, pointLightShadow.shadowIntensity, pointLightShadow.shadowBias, pointLightShadow.shadowRadius, vPointShadowCoord[ i ], pointLightShadow.shadowCameraNear, pointLightShadow.shadowCameraFar ) : 1.0;
		#endif
		RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
	}
	#pragma unroll_loop_end
#endif
#if ( NUM_SPOT_LIGHTS > 0 ) && defined( RE_Direct )
	SpotLight spotLight;
	vec4 spotColor;
	vec3 spotLightCoord;
	bool inSpotLightMap;
	#if defined( USE_SHADOWMAP ) && NUM_SPOT_LIGHT_SHADOWS > 0
	SpotLightShadow spotLightShadow;
	#endif
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_SPOT_LIGHTS; i ++ ) {
		spotLight = spotLights[ i ];
		getSpotLightInfo( spotLight, geometryPosition, directLight );
		#if ( UNROLLED_LOOP_INDEX < NUM_SPOT_LIGHT_SHADOWS_WITH_MAPS )
		#define SPOT_LIGHT_MAP_INDEX UNROLLED_LOOP_INDEX
		#elif ( UNROLLED_LOOP_INDEX < NUM_SPOT_LIGHT_SHADOWS )
		#define SPOT_LIGHT_MAP_INDEX NUM_SPOT_LIGHT_MAPS
		#else
		#define SPOT_LIGHT_MAP_INDEX ( UNROLLED_LOOP_INDEX - NUM_SPOT_LIGHT_SHADOWS + NUM_SPOT_LIGHT_SHADOWS_WITH_MAPS )
		#endif
		#if ( SPOT_LIGHT_MAP_INDEX < NUM_SPOT_LIGHT_MAPS )
			spotLightCoord = vSpotLightCoord[ i ].xyz / vSpotLightCoord[ i ].w;
			inSpotLightMap = all( lessThan( abs( spotLightCoord * 2. - 1. ), vec3( 1.0 ) ) );
			spotColor = texture2D( spotLightMap[ SPOT_LIGHT_MAP_INDEX ], spotLightCoord.xy );
			directLight.color = inSpotLightMap ? directLight.color * spotColor.rgb : directLight.color;
		#endif
		#undef SPOT_LIGHT_MAP_INDEX
		#if defined( USE_SHADOWMAP ) && ( UNROLLED_LOOP_INDEX < NUM_SPOT_LIGHT_SHADOWS )
		spotLightShadow = spotLightShadows[ i ];
		directLight.color *= ( directLight.visible && receiveShadow ) ? getShadow( spotShadowMap[ i ], spotLightShadow.shadowMapSize, spotLightShadow.shadowIntensity, spotLightShadow.shadowBias, spotLightShadow.shadowRadius, vSpotLightCoord[ i ] ) : 1.0;
		#endif
		RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
	}
	#pragma unroll_loop_end
#endif
#if ( NUM_DIR_LIGHTS > 0 ) && defined( RE_Direct )
	DirectionalLight directionalLight;
	#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
	DirectionalLightShadow directionalLightShadow;
	#endif
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_DIR_LIGHTS; i ++ ) {
		directionalLight = directionalLights[ i ];
		getDirectionalLightInfo( directionalLight, directLight );
		#if defined( USE_SHADOWMAP ) && ( UNROLLED_LOOP_INDEX < NUM_DIR_LIGHT_SHADOWS )
		directionalLightShadow = directionalLightShadows[ i ];
		directLight.color *= ( directLight.visible && receiveShadow ) ? getShadow( directionalShadowMap[ i ], directionalLightShadow.shadowMapSize, directionalLightShadow.shadowIntensity, directionalLightShadow.shadowBias, directionalLightShadow.shadowRadius, vDirectionalShadowCoord[ i ] ) : 1.0;
		#endif
		RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
	}
	#pragma unroll_loop_end
#endif
#if ( NUM_RECT_AREA_LIGHTS > 0 ) && defined( RE_Direct_RectArea )
	RectAreaLight rectAreaLight;
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_RECT_AREA_LIGHTS; i ++ ) {
		rectAreaLight = rectAreaLights[ i ];
		RE_Direct_RectArea( rectAreaLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
	}
	#pragma unroll_loop_end
#endif
#if defined( RE_IndirectDiffuse )
	vec3 iblIrradiance = vec3( 0.0 );
	vec3 irradiance = getAmbientLightIrradiance( ambientLightColor );
	#if defined( USE_LIGHT_PROBES )
		irradiance += getLightProbeIrradiance( lightProbe, geometryNormal );
	#endif
	#if ( NUM_HEMI_LIGHTS > 0 )
		#pragma unroll_loop_start
		for ( int i = 0; i < NUM_HEMI_LIGHTS; i ++ ) {
			irradiance += getHemisphereLightIrradiance( hemisphereLights[ i ], geometryNormal );
		}
		#pragma unroll_loop_end
	#endif
#endif
#if defined( RE_IndirectSpecular )
	vec3 radiance = vec3( 0.0 );
	vec3 clearcoatRadiance = vec3( 0.0 );
#endif`,lm=`#if defined( RE_IndirectDiffuse )
	#ifdef USE_LIGHTMAP
		vec4 lightMapTexel = texture2D( lightMap, vLightMapUv );
		vec3 lightMapIrradiance = lightMapTexel.rgb * lightMapIntensity;
		irradiance += lightMapIrradiance;
	#endif
	#if defined( USE_ENVMAP ) && defined( STANDARD ) && defined( ENVMAP_TYPE_CUBE_UV )
		iblIrradiance += getIBLIrradiance( geometryNormal );
	#endif
#endif
#if defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )
	#ifdef USE_ANISOTROPY
		radiance += getIBLAnisotropyRadiance( geometryViewDir, geometryNormal, material.roughness, material.anisotropyB, material.anisotropy );
	#else
		radiance += getIBLRadiance( geometryViewDir, geometryNormal, material.roughness );
	#endif
	#ifdef USE_CLEARCOAT
		clearcoatRadiance += getIBLRadiance( geometryViewDir, geometryClearcoatNormal, material.clearcoatRoughness );
	#endif
#endif`,um=`#if defined( RE_IndirectDiffuse )
	RE_IndirectDiffuse( irradiance, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
#endif
#if defined( RE_IndirectSpecular )
	RE_IndirectSpecular( radiance, iblIrradiance, clearcoatRadiance, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
#endif`,dm=`#if defined( USE_LOGDEPTHBUF )
	gl_FragDepth = vIsPerspective == 0.0 ? gl_FragCoord.z : log2( vFragDepth ) * logDepthBufFC * 0.5;
#endif`,hm=`#if defined( USE_LOGDEPTHBUF )
	uniform float logDepthBufFC;
	varying float vFragDepth;
	varying float vIsPerspective;
#endif`,fm=`#ifdef USE_LOGDEPTHBUF
	varying float vFragDepth;
	varying float vIsPerspective;
#endif`,pm=`#ifdef USE_LOGDEPTHBUF
	vFragDepth = 1.0 + gl_Position.w;
	vIsPerspective = float( isPerspectiveMatrix( projectionMatrix ) );
#endif`,mm=`#ifdef USE_MAP
	vec4 sampledDiffuseColor = texture2D( map, vMapUv );
	#ifdef DECODE_VIDEO_TEXTURE
		sampledDiffuseColor = sRGBTransferEOTF( sampledDiffuseColor );
	#endif
	diffuseColor *= sampledDiffuseColor;
#endif`,gm=`#ifdef USE_MAP
	uniform sampler2D map;
#endif`,_m=`#if defined( USE_MAP ) || defined( USE_ALPHAMAP )
	#if defined( USE_POINTS_UV )
		vec2 uv = vUv;
	#else
		vec2 uv = ( uvTransform * vec3( gl_PointCoord.x, 1.0 - gl_PointCoord.y, 1 ) ).xy;
	#endif
#endif
#ifdef USE_MAP
	diffuseColor *= texture2D( map, uv );
#endif
#ifdef USE_ALPHAMAP
	diffuseColor.a *= texture2D( alphaMap, uv ).g;
#endif`,vm=`#if defined( USE_POINTS_UV )
	varying vec2 vUv;
#else
	#if defined( USE_MAP ) || defined( USE_ALPHAMAP )
		uniform mat3 uvTransform;
	#endif
#endif
#ifdef USE_MAP
	uniform sampler2D map;
#endif
#ifdef USE_ALPHAMAP
	uniform sampler2D alphaMap;
#endif`,xm=`float metalnessFactor = metalness;
#ifdef USE_METALNESSMAP
	vec4 texelMetalness = texture2D( metalnessMap, vMetalnessMapUv );
	metalnessFactor *= texelMetalness.b;
#endif`,Mm=`#ifdef USE_METALNESSMAP
	uniform sampler2D metalnessMap;
#endif`,Sm=`#ifdef USE_INSTANCING_MORPH
	float morphTargetInfluences[ MORPHTARGETS_COUNT ];
	float morphTargetBaseInfluence = texelFetch( morphTexture, ivec2( 0, gl_InstanceID ), 0 ).r;
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		morphTargetInfluences[i] =  texelFetch( morphTexture, ivec2( i + 1, gl_InstanceID ), 0 ).r;
	}
#endif`,ym=`#if defined( USE_MORPHCOLORS )
	vColor *= morphTargetBaseInfluence;
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		#if defined( USE_COLOR_ALPHA )
			if ( morphTargetInfluences[ i ] != 0.0 ) vColor += getMorph( gl_VertexID, i, 2 ) * morphTargetInfluences[ i ];
		#elif defined( USE_COLOR )
			if ( morphTargetInfluences[ i ] != 0.0 ) vColor += getMorph( gl_VertexID, i, 2 ).rgb * morphTargetInfluences[ i ];
		#endif
	}
#endif`,Tm=`#ifdef USE_MORPHNORMALS
	objectNormal *= morphTargetBaseInfluence;
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		if ( morphTargetInfluences[ i ] != 0.0 ) objectNormal += getMorph( gl_VertexID, i, 1 ).xyz * morphTargetInfluences[ i ];
	}
#endif`,Em=`#ifdef USE_MORPHTARGETS
	#ifndef USE_INSTANCING_MORPH
		uniform float morphTargetBaseInfluence;
		uniform float morphTargetInfluences[ MORPHTARGETS_COUNT ];
	#endif
	uniform sampler2DArray morphTargetsTexture;
	uniform ivec2 morphTargetsTextureSize;
	vec4 getMorph( const in int vertexIndex, const in int morphTargetIndex, const in int offset ) {
		int texelIndex = vertexIndex * MORPHTARGETS_TEXTURE_STRIDE + offset;
		int y = texelIndex / morphTargetsTextureSize.x;
		int x = texelIndex - y * morphTargetsTextureSize.x;
		ivec3 morphUV = ivec3( x, y, morphTargetIndex );
		return texelFetch( morphTargetsTexture, morphUV, 0 );
	}
#endif`,Am=`#ifdef USE_MORPHTARGETS
	transformed *= morphTargetBaseInfluence;
	for ( int i = 0; i < MORPHTARGETS_COUNT; i ++ ) {
		if ( morphTargetInfluences[ i ] != 0.0 ) transformed += getMorph( gl_VertexID, i, 0 ).xyz * morphTargetInfluences[ i ];
	}
#endif`,Rm=`float faceDirection = gl_FrontFacing ? 1.0 : - 1.0;
#ifdef FLAT_SHADED
	vec3 fdx = dFdx( vViewPosition );
	vec3 fdy = dFdy( vViewPosition );
	vec3 normal = normalize( cross( fdx, fdy ) );
#else
	vec3 normal = normalize( vNormal );
	#ifdef DOUBLE_SIDED
		normal *= faceDirection;
	#endif
#endif
#if defined( USE_NORMALMAP_TANGENTSPACE ) || defined( USE_CLEARCOAT_NORMALMAP ) || defined( USE_ANISOTROPY )
	#ifdef USE_TANGENT
		mat3 tbn = mat3( normalize( vTangent ), normalize( vBitangent ), normal );
	#else
		mat3 tbn = getTangentFrame( - vViewPosition, normal,
		#if defined( USE_NORMALMAP )
			vNormalMapUv
		#elif defined( USE_CLEARCOAT_NORMALMAP )
			vClearcoatNormalMapUv
		#else
			vUv
		#endif
		);
	#endif
	#if defined( DOUBLE_SIDED ) && ! defined( FLAT_SHADED )
		tbn[0] *= faceDirection;
		tbn[1] *= faceDirection;
	#endif
#endif
#ifdef USE_CLEARCOAT_NORMALMAP
	#ifdef USE_TANGENT
		mat3 tbn2 = mat3( normalize( vTangent ), normalize( vBitangent ), normal );
	#else
		mat3 tbn2 = getTangentFrame( - vViewPosition, normal, vClearcoatNormalMapUv );
	#endif
	#if defined( DOUBLE_SIDED ) && ! defined( FLAT_SHADED )
		tbn2[0] *= faceDirection;
		tbn2[1] *= faceDirection;
	#endif
#endif
vec3 nonPerturbedNormal = normal;`,bm=`#ifdef USE_NORMALMAP_OBJECTSPACE
	normal = texture2D( normalMap, vNormalMapUv ).xyz * 2.0 - 1.0;
	#ifdef FLIP_SIDED
		normal = - normal;
	#endif
	#ifdef DOUBLE_SIDED
		normal = normal * faceDirection;
	#endif
	normal = normalize( normalMatrix * normal );
#elif defined( USE_NORMALMAP_TANGENTSPACE )
	vec3 mapN = texture2D( normalMap, vNormalMapUv ).xyz * 2.0 - 1.0;
	mapN.xy *= normalScale;
	normal = normalize( tbn * mapN );
#elif defined( USE_BUMPMAP )
	normal = perturbNormalArb( - vViewPosition, normal, dHdxy_fwd(), faceDirection );
#endif`,Cm=`#ifndef FLAT_SHADED
	varying vec3 vNormal;
	#ifdef USE_TANGENT
		varying vec3 vTangent;
		varying vec3 vBitangent;
	#endif
#endif`,wm=`#ifndef FLAT_SHADED
	varying vec3 vNormal;
	#ifdef USE_TANGENT
		varying vec3 vTangent;
		varying vec3 vBitangent;
	#endif
#endif`,Lm=`#ifndef FLAT_SHADED
	vNormal = normalize( transformedNormal );
	#ifdef USE_TANGENT
		vTangent = normalize( transformedTangent );
		vBitangent = normalize( cross( vNormal, vTangent ) * tangent.w );
	#endif
#endif`,Pm=`#ifdef USE_NORMALMAP
	uniform sampler2D normalMap;
	uniform vec2 normalScale;
#endif
#ifdef USE_NORMALMAP_OBJECTSPACE
	uniform mat3 normalMatrix;
#endif
#if ! defined ( USE_TANGENT ) && ( defined ( USE_NORMALMAP_TANGENTSPACE ) || defined ( USE_CLEARCOAT_NORMALMAP ) || defined( USE_ANISOTROPY ) )
	mat3 getTangentFrame( vec3 eye_pos, vec3 surf_norm, vec2 uv ) {
		vec3 q0 = dFdx( eye_pos.xyz );
		vec3 q1 = dFdy( eye_pos.xyz );
		vec2 st0 = dFdx( uv.st );
		vec2 st1 = dFdy( uv.st );
		vec3 N = surf_norm;
		vec3 q1perp = cross( q1, N );
		vec3 q0perp = cross( N, q0 );
		vec3 T = q1perp * st0.x + q0perp * st1.x;
		vec3 B = q1perp * st0.y + q0perp * st1.y;
		float det = max( dot( T, T ), dot( B, B ) );
		float scale = ( det == 0.0 ) ? 0.0 : inversesqrt( det );
		return mat3( T * scale, B * scale, N );
	}
#endif`,Im=`#ifdef USE_CLEARCOAT
	vec3 clearcoatNormal = nonPerturbedNormal;
#endif`,Dm=`#ifdef USE_CLEARCOAT_NORMALMAP
	vec3 clearcoatMapN = texture2D( clearcoatNormalMap, vClearcoatNormalMapUv ).xyz * 2.0 - 1.0;
	clearcoatMapN.xy *= clearcoatNormalScale;
	clearcoatNormal = normalize( tbn2 * clearcoatMapN );
#endif`,Um=`#ifdef USE_CLEARCOATMAP
	uniform sampler2D clearcoatMap;
#endif
#ifdef USE_CLEARCOAT_NORMALMAP
	uniform sampler2D clearcoatNormalMap;
	uniform vec2 clearcoatNormalScale;
#endif
#ifdef USE_CLEARCOAT_ROUGHNESSMAP
	uniform sampler2D clearcoatRoughnessMap;
#endif`,Bm=`#ifdef USE_IRIDESCENCEMAP
	uniform sampler2D iridescenceMap;
#endif
#ifdef USE_IRIDESCENCE_THICKNESSMAP
	uniform sampler2D iridescenceThicknessMap;
#endif`,Nm=`#ifdef OPAQUE
diffuseColor.a = 1.0;
#endif
#ifdef USE_TRANSMISSION
diffuseColor.a *= material.transmissionAlpha;
#endif
gl_FragColor = vec4( outgoingLight, diffuseColor.a );`,Fm=`vec3 packNormalToRGB( const in vec3 normal ) {
	return normalize( normal ) * 0.5 + 0.5;
}
vec3 unpackRGBToNormal( const in vec3 rgb ) {
	return 2.0 * rgb.xyz - 1.0;
}
const float PackUpscale = 256. / 255.;const float UnpackDownscale = 255. / 256.;const float ShiftRight8 = 1. / 256.;
const float Inv255 = 1. / 255.;
const vec4 PackFactors = vec4( 1.0, 256.0, 256.0 * 256.0, 256.0 * 256.0 * 256.0 );
const vec2 UnpackFactors2 = vec2( UnpackDownscale, 1.0 / PackFactors.g );
const vec3 UnpackFactors3 = vec3( UnpackDownscale / PackFactors.rg, 1.0 / PackFactors.b );
const vec4 UnpackFactors4 = vec4( UnpackDownscale / PackFactors.rgb, 1.0 / PackFactors.a );
vec4 packDepthToRGBA( const in float v ) {
	if( v <= 0.0 )
		return vec4( 0., 0., 0., 0. );
	if( v >= 1.0 )
		return vec4( 1., 1., 1., 1. );
	float vuf;
	float af = modf( v * PackFactors.a, vuf );
	float bf = modf( vuf * ShiftRight8, vuf );
	float gf = modf( vuf * ShiftRight8, vuf );
	return vec4( vuf * Inv255, gf * PackUpscale, bf * PackUpscale, af );
}
vec3 packDepthToRGB( const in float v ) {
	if( v <= 0.0 )
		return vec3( 0., 0., 0. );
	if( v >= 1.0 )
		return vec3( 1., 1., 1. );
	float vuf;
	float bf = modf( v * PackFactors.b, vuf );
	float gf = modf( vuf * ShiftRight8, vuf );
	return vec3( vuf * Inv255, gf * PackUpscale, bf );
}
vec2 packDepthToRG( const in float v ) {
	if( v <= 0.0 )
		return vec2( 0., 0. );
	if( v >= 1.0 )
		return vec2( 1., 1. );
	float vuf;
	float gf = modf( v * 256., vuf );
	return vec2( vuf * Inv255, gf );
}
float unpackRGBAToDepth( const in vec4 v ) {
	return dot( v, UnpackFactors4 );
}
float unpackRGBToDepth( const in vec3 v ) {
	return dot( v, UnpackFactors3 );
}
float unpackRGToDepth( const in vec2 v ) {
	return v.r * UnpackFactors2.r + v.g * UnpackFactors2.g;
}
vec4 pack2HalfToRGBA( const in vec2 v ) {
	vec4 r = vec4( v.x, fract( v.x * 255.0 ), v.y, fract( v.y * 255.0 ) );
	return vec4( r.x - r.y / 255.0, r.y, r.z - r.w / 255.0, r.w );
}
vec2 unpackRGBATo2Half( const in vec4 v ) {
	return vec2( v.x + ( v.y / 255.0 ), v.z + ( v.w / 255.0 ) );
}
float viewZToOrthographicDepth( const in float viewZ, const in float near, const in float far ) {
	return ( viewZ + near ) / ( near - far );
}
float orthographicDepthToViewZ( const in float depth, const in float near, const in float far ) {
	return depth * ( near - far ) - near;
}
float viewZToPerspectiveDepth( const in float viewZ, const in float near, const in float far ) {
	return ( ( near + viewZ ) * far ) / ( ( far - near ) * viewZ );
}
float perspectiveDepthToViewZ( const in float depth, const in float near, const in float far ) {
	return ( near * far ) / ( ( far - near ) * depth - far );
}`,Gm=`#ifdef PREMULTIPLIED_ALPHA
	gl_FragColor.rgb *= gl_FragColor.a;
#endif`,Om=`vec4 mvPosition = vec4( transformed, 1.0 );
#ifdef USE_BATCHING
	mvPosition = batchingMatrix * mvPosition;
#endif
#ifdef USE_INSTANCING
	mvPosition = instanceMatrix * mvPosition;
#endif
mvPosition = modelViewMatrix * mvPosition;
gl_Position = projectionMatrix * mvPosition;`,zm=`#ifdef DITHERING
	gl_FragColor.rgb = dithering( gl_FragColor.rgb );
#endif`,Hm=`#ifdef DITHERING
	vec3 dithering( vec3 color ) {
		float grid_position = rand( gl_FragCoord.xy );
		vec3 dither_shift_RGB = vec3( 0.25 / 255.0, -0.25 / 255.0, 0.25 / 255.0 );
		dither_shift_RGB = mix( 2.0 * dither_shift_RGB, -2.0 * dither_shift_RGB, grid_position );
		return color + dither_shift_RGB;
	}
#endif`,km=`float roughnessFactor = roughness;
#ifdef USE_ROUGHNESSMAP
	vec4 texelRoughness = texture2D( roughnessMap, vRoughnessMapUv );
	roughnessFactor *= texelRoughness.g;
#endif`,Vm=`#ifdef USE_ROUGHNESSMAP
	uniform sampler2D roughnessMap;
#endif`,Wm=`#if NUM_SPOT_LIGHT_COORDS > 0
	varying vec4 vSpotLightCoord[ NUM_SPOT_LIGHT_COORDS ];
#endif
#if NUM_SPOT_LIGHT_MAPS > 0
	uniform sampler2D spotLightMap[ NUM_SPOT_LIGHT_MAPS ];
#endif
#ifdef USE_SHADOWMAP
	#if NUM_DIR_LIGHT_SHADOWS > 0
		uniform sampler2D directionalShadowMap[ NUM_DIR_LIGHT_SHADOWS ];
		varying vec4 vDirectionalShadowCoord[ NUM_DIR_LIGHT_SHADOWS ];
		struct DirectionalLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
		};
		uniform DirectionalLightShadow directionalLightShadows[ NUM_DIR_LIGHT_SHADOWS ];
	#endif
	#if NUM_SPOT_LIGHT_SHADOWS > 0
		uniform sampler2D spotShadowMap[ NUM_SPOT_LIGHT_SHADOWS ];
		struct SpotLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
		};
		uniform SpotLightShadow spotLightShadows[ NUM_SPOT_LIGHT_SHADOWS ];
	#endif
	#if NUM_POINT_LIGHT_SHADOWS > 0
		uniform sampler2D pointShadowMap[ NUM_POINT_LIGHT_SHADOWS ];
		varying vec4 vPointShadowCoord[ NUM_POINT_LIGHT_SHADOWS ];
		struct PointLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
			float shadowCameraNear;
			float shadowCameraFar;
		};
		uniform PointLightShadow pointLightShadows[ NUM_POINT_LIGHT_SHADOWS ];
	#endif
	float texture2DCompare( sampler2D depths, vec2 uv, float compare ) {
		return step( compare, unpackRGBAToDepth( texture2D( depths, uv ) ) );
	}
	vec2 texture2DDistribution( sampler2D shadow, vec2 uv ) {
		return unpackRGBATo2Half( texture2D( shadow, uv ) );
	}
	float VSMShadow (sampler2D shadow, vec2 uv, float compare ){
		float occlusion = 1.0;
		vec2 distribution = texture2DDistribution( shadow, uv );
		float hard_shadow = step( compare , distribution.x );
		if (hard_shadow != 1.0 ) {
			float distance = compare - distribution.x ;
			float variance = max( 0.00000, distribution.y * distribution.y );
			float softness_probability = variance / (variance + distance * distance );			softness_probability = clamp( ( softness_probability - 0.3 ) / ( 0.95 - 0.3 ), 0.0, 1.0 );			occlusion = clamp( max( hard_shadow, softness_probability ), 0.0, 1.0 );
		}
		return occlusion;
	}
	float getShadow( sampler2D shadowMap, vec2 shadowMapSize, float shadowIntensity, float shadowBias, float shadowRadius, vec4 shadowCoord ) {
		float shadow = 1.0;
		shadowCoord.xyz /= shadowCoord.w;
		shadowCoord.z += shadowBias;
		bool inFrustum = shadowCoord.x >= 0.0 && shadowCoord.x <= 1.0 && shadowCoord.y >= 0.0 && shadowCoord.y <= 1.0;
		bool frustumTest = inFrustum && shadowCoord.z <= 1.0;
		if ( frustumTest ) {
		#if defined( SHADOWMAP_TYPE_PCF )
			vec2 texelSize = vec2( 1.0 ) / shadowMapSize;
			float dx0 = - texelSize.x * shadowRadius;
			float dy0 = - texelSize.y * shadowRadius;
			float dx1 = + texelSize.x * shadowRadius;
			float dy1 = + texelSize.y * shadowRadius;
			float dx2 = dx0 / 2.0;
			float dy2 = dy0 / 2.0;
			float dx3 = dx1 / 2.0;
			float dy3 = dy1 / 2.0;
			shadow = (
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx0, dy0 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( 0.0, dy0 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx1, dy0 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx2, dy2 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( 0.0, dy2 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx3, dy2 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx0, 0.0 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx2, 0.0 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy, shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx3, 0.0 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx1, 0.0 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx2, dy3 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( 0.0, dy3 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx3, dy3 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx0, dy1 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( 0.0, dy1 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, shadowCoord.xy + vec2( dx1, dy1 ), shadowCoord.z )
			) * ( 1.0 / 17.0 );
		#elif defined( SHADOWMAP_TYPE_PCF_SOFT )
			vec2 texelSize = vec2( 1.0 ) / shadowMapSize;
			float dx = texelSize.x;
			float dy = texelSize.y;
			vec2 uv = shadowCoord.xy;
			vec2 f = fract( uv * shadowMapSize + 0.5 );
			uv -= f * texelSize;
			shadow = (
				texture2DCompare( shadowMap, uv, shadowCoord.z ) +
				texture2DCompare( shadowMap, uv + vec2( dx, 0.0 ), shadowCoord.z ) +
				texture2DCompare( shadowMap, uv + vec2( 0.0, dy ), shadowCoord.z ) +
				texture2DCompare( shadowMap, uv + texelSize, shadowCoord.z ) +
				mix( texture2DCompare( shadowMap, uv + vec2( -dx, 0.0 ), shadowCoord.z ),
					 texture2DCompare( shadowMap, uv + vec2( 2.0 * dx, 0.0 ), shadowCoord.z ),
					 f.x ) +
				mix( texture2DCompare( shadowMap, uv + vec2( -dx, dy ), shadowCoord.z ),
					 texture2DCompare( shadowMap, uv + vec2( 2.0 * dx, dy ), shadowCoord.z ),
					 f.x ) +
				mix( texture2DCompare( shadowMap, uv + vec2( 0.0, -dy ), shadowCoord.z ),
					 texture2DCompare( shadowMap, uv + vec2( 0.0, 2.0 * dy ), shadowCoord.z ),
					 f.y ) +
				mix( texture2DCompare( shadowMap, uv + vec2( dx, -dy ), shadowCoord.z ),
					 texture2DCompare( shadowMap, uv + vec2( dx, 2.0 * dy ), shadowCoord.z ),
					 f.y ) +
				mix( mix( texture2DCompare( shadowMap, uv + vec2( -dx, -dy ), shadowCoord.z ),
						  texture2DCompare( shadowMap, uv + vec2( 2.0 * dx, -dy ), shadowCoord.z ),
						  f.x ),
					 mix( texture2DCompare( shadowMap, uv + vec2( -dx, 2.0 * dy ), shadowCoord.z ),
						  texture2DCompare( shadowMap, uv + vec2( 2.0 * dx, 2.0 * dy ), shadowCoord.z ),
						  f.x ),
					 f.y )
			) * ( 1.0 / 9.0 );
		#elif defined( SHADOWMAP_TYPE_VSM )
			shadow = VSMShadow( shadowMap, shadowCoord.xy, shadowCoord.z );
		#else
			shadow = texture2DCompare( shadowMap, shadowCoord.xy, shadowCoord.z );
		#endif
		}
		return mix( 1.0, shadow, shadowIntensity );
	}
	vec2 cubeToUV( vec3 v, float texelSizeY ) {
		vec3 absV = abs( v );
		float scaleToCube = 1.0 / max( absV.x, max( absV.y, absV.z ) );
		absV *= scaleToCube;
		v *= scaleToCube * ( 1.0 - 2.0 * texelSizeY );
		vec2 planar = v.xy;
		float almostATexel = 1.5 * texelSizeY;
		float almostOne = 1.0 - almostATexel;
		if ( absV.z >= almostOne ) {
			if ( v.z > 0.0 )
				planar.x = 4.0 - v.x;
		} else if ( absV.x >= almostOne ) {
			float signX = sign( v.x );
			planar.x = v.z * signX + 2.0 * signX;
		} else if ( absV.y >= almostOne ) {
			float signY = sign( v.y );
			planar.x = v.x + 2.0 * signY + 2.0;
			planar.y = v.z * signY - 2.0;
		}
		return vec2( 0.125, 0.25 ) * planar + vec2( 0.375, 0.75 );
	}
	float getPointShadow( sampler2D shadowMap, vec2 shadowMapSize, float shadowIntensity, float shadowBias, float shadowRadius, vec4 shadowCoord, float shadowCameraNear, float shadowCameraFar ) {
		float shadow = 1.0;
		vec3 lightToPosition = shadowCoord.xyz;
		
		float lightToPositionLength = length( lightToPosition );
		if ( lightToPositionLength - shadowCameraFar <= 0.0 && lightToPositionLength - shadowCameraNear >= 0.0 ) {
			float dp = ( lightToPositionLength - shadowCameraNear ) / ( shadowCameraFar - shadowCameraNear );			dp += shadowBias;
			vec3 bd3D = normalize( lightToPosition );
			vec2 texelSize = vec2( 1.0 ) / ( shadowMapSize * vec2( 4.0, 2.0 ) );
			#if defined( SHADOWMAP_TYPE_PCF ) || defined( SHADOWMAP_TYPE_PCF_SOFT ) || defined( SHADOWMAP_TYPE_VSM )
				vec2 offset = vec2( - 1, 1 ) * shadowRadius * texelSize.y;
				shadow = (
					texture2DCompare( shadowMap, cubeToUV( bd3D + offset.xyy, texelSize.y ), dp ) +
					texture2DCompare( shadowMap, cubeToUV( bd3D + offset.yyy, texelSize.y ), dp ) +
					texture2DCompare( shadowMap, cubeToUV( bd3D + offset.xyx, texelSize.y ), dp ) +
					texture2DCompare( shadowMap, cubeToUV( bd3D + offset.yyx, texelSize.y ), dp ) +
					texture2DCompare( shadowMap, cubeToUV( bd3D, texelSize.y ), dp ) +
					texture2DCompare( shadowMap, cubeToUV( bd3D + offset.xxy, texelSize.y ), dp ) +
					texture2DCompare( shadowMap, cubeToUV( bd3D + offset.yxy, texelSize.y ), dp ) +
					texture2DCompare( shadowMap, cubeToUV( bd3D + offset.xxx, texelSize.y ), dp ) +
					texture2DCompare( shadowMap, cubeToUV( bd3D + offset.yxx, texelSize.y ), dp )
				) * ( 1.0 / 9.0 );
			#else
				shadow = texture2DCompare( shadowMap, cubeToUV( bd3D, texelSize.y ), dp );
			#endif
		}
		return mix( 1.0, shadow, shadowIntensity );
	}
#endif`,Ym=`#if NUM_SPOT_LIGHT_COORDS > 0
	uniform mat4 spotLightMatrix[ NUM_SPOT_LIGHT_COORDS ];
	varying vec4 vSpotLightCoord[ NUM_SPOT_LIGHT_COORDS ];
#endif
#ifdef USE_SHADOWMAP
	#if NUM_DIR_LIGHT_SHADOWS > 0
		uniform mat4 directionalShadowMatrix[ NUM_DIR_LIGHT_SHADOWS ];
		varying vec4 vDirectionalShadowCoord[ NUM_DIR_LIGHT_SHADOWS ];
		struct DirectionalLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
		};
		uniform DirectionalLightShadow directionalLightShadows[ NUM_DIR_LIGHT_SHADOWS ];
	#endif
	#if NUM_SPOT_LIGHT_SHADOWS > 0
		struct SpotLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
		};
		uniform SpotLightShadow spotLightShadows[ NUM_SPOT_LIGHT_SHADOWS ];
	#endif
	#if NUM_POINT_LIGHT_SHADOWS > 0
		uniform mat4 pointShadowMatrix[ NUM_POINT_LIGHT_SHADOWS ];
		varying vec4 vPointShadowCoord[ NUM_POINT_LIGHT_SHADOWS ];
		struct PointLightShadow {
			float shadowIntensity;
			float shadowBias;
			float shadowNormalBias;
			float shadowRadius;
			vec2 shadowMapSize;
			float shadowCameraNear;
			float shadowCameraFar;
		};
		uniform PointLightShadow pointLightShadows[ NUM_POINT_LIGHT_SHADOWS ];
	#endif
#endif`,Km=`#if ( defined( USE_SHADOWMAP ) && ( NUM_DIR_LIGHT_SHADOWS > 0 || NUM_POINT_LIGHT_SHADOWS > 0 ) ) || ( NUM_SPOT_LIGHT_COORDS > 0 )
	vec3 shadowWorldNormal = inverseTransformDirection( transformedNormal, viewMatrix );
	vec4 shadowWorldPosition;
#endif
#if defined( USE_SHADOWMAP )
	#if NUM_DIR_LIGHT_SHADOWS > 0
		#pragma unroll_loop_start
		for ( int i = 0; i < NUM_DIR_LIGHT_SHADOWS; i ++ ) {
			shadowWorldPosition = worldPosition + vec4( shadowWorldNormal * directionalLightShadows[ i ].shadowNormalBias, 0 );
			vDirectionalShadowCoord[ i ] = directionalShadowMatrix[ i ] * shadowWorldPosition;
		}
		#pragma unroll_loop_end
	#endif
	#if NUM_POINT_LIGHT_SHADOWS > 0
		#pragma unroll_loop_start
		for ( int i = 0; i < NUM_POINT_LIGHT_SHADOWS; i ++ ) {
			shadowWorldPosition = worldPosition + vec4( shadowWorldNormal * pointLightShadows[ i ].shadowNormalBias, 0 );
			vPointShadowCoord[ i ] = pointShadowMatrix[ i ] * shadowWorldPosition;
		}
		#pragma unroll_loop_end
	#endif
#endif
#if NUM_SPOT_LIGHT_COORDS > 0
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_SPOT_LIGHT_COORDS; i ++ ) {
		shadowWorldPosition = worldPosition;
		#if ( defined( USE_SHADOWMAP ) && UNROLLED_LOOP_INDEX < NUM_SPOT_LIGHT_SHADOWS )
			shadowWorldPosition.xyz += shadowWorldNormal * spotLightShadows[ i ].shadowNormalBias;
		#endif
		vSpotLightCoord[ i ] = spotLightMatrix[ i ] * shadowWorldPosition;
	}
	#pragma unroll_loop_end
#endif`,Xm=`float getShadowMask() {
	float shadow = 1.0;
	#ifdef USE_SHADOWMAP
	#if NUM_DIR_LIGHT_SHADOWS > 0
	DirectionalLightShadow directionalLight;
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_DIR_LIGHT_SHADOWS; i ++ ) {
		directionalLight = directionalLightShadows[ i ];
		shadow *= receiveShadow ? getShadow( directionalShadowMap[ i ], directionalLight.shadowMapSize, directionalLight.shadowIntensity, directionalLight.shadowBias, directionalLight.shadowRadius, vDirectionalShadowCoord[ i ] ) : 1.0;
	}
	#pragma unroll_loop_end
	#endif
	#if NUM_SPOT_LIGHT_SHADOWS > 0
	SpotLightShadow spotLight;
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_SPOT_LIGHT_SHADOWS; i ++ ) {
		spotLight = spotLightShadows[ i ];
		shadow *= receiveShadow ? getShadow( spotShadowMap[ i ], spotLight.shadowMapSize, spotLight.shadowIntensity, spotLight.shadowBias, spotLight.shadowRadius, vSpotLightCoord[ i ] ) : 1.0;
	}
	#pragma unroll_loop_end
	#endif
	#if NUM_POINT_LIGHT_SHADOWS > 0
	PointLightShadow pointLight;
	#pragma unroll_loop_start
	for ( int i = 0; i < NUM_POINT_LIGHT_SHADOWS; i ++ ) {
		pointLight = pointLightShadows[ i ];
		shadow *= receiveShadow ? getPointShadow( pointShadowMap[ i ], pointLight.shadowMapSize, pointLight.shadowIntensity, pointLight.shadowBias, pointLight.shadowRadius, vPointShadowCoord[ i ], pointLight.shadowCameraNear, pointLight.shadowCameraFar ) : 1.0;
	}
	#pragma unroll_loop_end
	#endif
	#endif
	return shadow;
}`,qm=`#ifdef USE_SKINNING
	mat4 boneMatX = getBoneMatrix( skinIndex.x );
	mat4 boneMatY = getBoneMatrix( skinIndex.y );
	mat4 boneMatZ = getBoneMatrix( skinIndex.z );
	mat4 boneMatW = getBoneMatrix( skinIndex.w );
#endif`,$m=`#ifdef USE_SKINNING
	uniform mat4 bindMatrix;
	uniform mat4 bindMatrixInverse;
	uniform highp sampler2D boneTexture;
	mat4 getBoneMatrix( const in float i ) {
		int size = textureSize( boneTexture, 0 ).x;
		int j = int( i ) * 4;
		int x = j % size;
		int y = j / size;
		vec4 v1 = texelFetch( boneTexture, ivec2( x, y ), 0 );
		vec4 v2 = texelFetch( boneTexture, ivec2( x + 1, y ), 0 );
		vec4 v3 = texelFetch( boneTexture, ivec2( x + 2, y ), 0 );
		vec4 v4 = texelFetch( boneTexture, ivec2( x + 3, y ), 0 );
		return mat4( v1, v2, v3, v4 );
	}
#endif`,Zm=`#ifdef USE_SKINNING
	vec4 skinVertex = bindMatrix * vec4( transformed, 1.0 );
	vec4 skinned = vec4( 0.0 );
	skinned += boneMatX * skinVertex * skinWeight.x;
	skinned += boneMatY * skinVertex * skinWeight.y;
	skinned += boneMatZ * skinVertex * skinWeight.z;
	skinned += boneMatW * skinVertex * skinWeight.w;
	transformed = ( bindMatrixInverse * skinned ).xyz;
#endif`,Qm=`#ifdef USE_SKINNING
	mat4 skinMatrix = mat4( 0.0 );
	skinMatrix += skinWeight.x * boneMatX;
	skinMatrix += skinWeight.y * boneMatY;
	skinMatrix += skinWeight.z * boneMatZ;
	skinMatrix += skinWeight.w * boneMatW;
	skinMatrix = bindMatrixInverse * skinMatrix * bindMatrix;
	objectNormal = vec4( skinMatrix * vec4( objectNormal, 0.0 ) ).xyz;
	#ifdef USE_TANGENT
		objectTangent = vec4( skinMatrix * vec4( objectTangent, 0.0 ) ).xyz;
	#endif
#endif`,jm=`float specularStrength;
#ifdef USE_SPECULARMAP
	vec4 texelSpecular = texture2D( specularMap, vSpecularMapUv );
	specularStrength = texelSpecular.r;
#else
	specularStrength = 1.0;
#endif`,Jm=`#ifdef USE_SPECULARMAP
	uniform sampler2D specularMap;
#endif`,t1=`#if defined( TONE_MAPPING )
	gl_FragColor.rgb = toneMapping( gl_FragColor.rgb );
#endif`,e1=`#ifndef saturate
#define saturate( a ) clamp( a, 0.0, 1.0 )
#endif
uniform float toneMappingExposure;
vec3 LinearToneMapping( vec3 color ) {
	return saturate( toneMappingExposure * color );
}
vec3 ReinhardToneMapping( vec3 color ) {
	color *= toneMappingExposure;
	return saturate( color / ( vec3( 1.0 ) + color ) );
}
vec3 CineonToneMapping( vec3 color ) {
	color *= toneMappingExposure;
	color = max( vec3( 0.0 ), color - 0.004 );
	return pow( ( color * ( 6.2 * color + 0.5 ) ) / ( color * ( 6.2 * color + 1.7 ) + 0.06 ), vec3( 2.2 ) );
}
vec3 RRTAndODTFit( vec3 v ) {
	vec3 a = v * ( v + 0.0245786 ) - 0.000090537;
	vec3 b = v * ( 0.983729 * v + 0.4329510 ) + 0.238081;
	return a / b;
}
vec3 ACESFilmicToneMapping( vec3 color ) {
	const mat3 ACESInputMat = mat3(
		vec3( 0.59719, 0.07600, 0.02840 ),		vec3( 0.35458, 0.90834, 0.13383 ),
		vec3( 0.04823, 0.01566, 0.83777 )
	);
	const mat3 ACESOutputMat = mat3(
		vec3(  1.60475, -0.10208, -0.00327 ),		vec3( -0.53108,  1.10813, -0.07276 ),
		vec3( -0.07367, -0.00605,  1.07602 )
	);
	color *= toneMappingExposure / 0.6;
	color = ACESInputMat * color;
	color = RRTAndODTFit( color );
	color = ACESOutputMat * color;
	return saturate( color );
}
const mat3 LINEAR_REC2020_TO_LINEAR_SRGB = mat3(
	vec3( 1.6605, - 0.1246, - 0.0182 ),
	vec3( - 0.5876, 1.1329, - 0.1006 ),
	vec3( - 0.0728, - 0.0083, 1.1187 )
);
const mat3 LINEAR_SRGB_TO_LINEAR_REC2020 = mat3(
	vec3( 0.6274, 0.0691, 0.0164 ),
	vec3( 0.3293, 0.9195, 0.0880 ),
	vec3( 0.0433, 0.0113, 0.8956 )
);
vec3 agxDefaultContrastApprox( vec3 x ) {
	vec3 x2 = x * x;
	vec3 x4 = x2 * x2;
	return + 15.5 * x4 * x2
		- 40.14 * x4 * x
		+ 31.96 * x4
		- 6.868 * x2 * x
		+ 0.4298 * x2
		+ 0.1191 * x
		- 0.00232;
}
vec3 AgXToneMapping( vec3 color ) {
	const mat3 AgXInsetMatrix = mat3(
		vec3( 0.856627153315983, 0.137318972929847, 0.11189821299995 ),
		vec3( 0.0951212405381588, 0.761241990602591, 0.0767994186031903 ),
		vec3( 0.0482516061458583, 0.101439036467562, 0.811302368396859 )
	);
	const mat3 AgXOutsetMatrix = mat3(
		vec3( 1.1271005818144368, - 0.1413297634984383, - 0.14132976349843826 ),
		vec3( - 0.11060664309660323, 1.157823702216272, - 0.11060664309660294 ),
		vec3( - 0.016493938717834573, - 0.016493938717834257, 1.2519364065950405 )
	);
	const float AgxMinEv = - 12.47393;	const float AgxMaxEv = 4.026069;
	color *= toneMappingExposure;
	color = LINEAR_SRGB_TO_LINEAR_REC2020 * color;
	color = AgXInsetMatrix * color;
	color = max( color, 1e-10 );	color = log2( color );
	color = ( color - AgxMinEv ) / ( AgxMaxEv - AgxMinEv );
	color = clamp( color, 0.0, 1.0 );
	color = agxDefaultContrastApprox( color );
	color = AgXOutsetMatrix * color;
	color = pow( max( vec3( 0.0 ), color ), vec3( 2.2 ) );
	color = LINEAR_REC2020_TO_LINEAR_SRGB * color;
	color = clamp( color, 0.0, 1.0 );
	return color;
}
vec3 NeutralToneMapping( vec3 color ) {
	const float StartCompression = 0.8 - 0.04;
	const float Desaturation = 0.15;
	color *= toneMappingExposure;
	float x = min( color.r, min( color.g, color.b ) );
	float offset = x < 0.08 ? x - 6.25 * x * x : 0.04;
	color -= offset;
	float peak = max( color.r, max( color.g, color.b ) );
	if ( peak < StartCompression ) return color;
	float d = 1. - StartCompression;
	float newPeak = 1. - d * d / ( peak + d - StartCompression );
	color *= newPeak / peak;
	float g = 1. - 1. / ( Desaturation * ( peak - newPeak ) + 1. );
	return mix( color, vec3( newPeak ), g );
}
vec3 CustomToneMapping( vec3 color ) { return color; }`,n1=`#ifdef USE_TRANSMISSION
	material.transmission = transmission;
	material.transmissionAlpha = 1.0;
	material.thickness = thickness;
	material.attenuationDistance = attenuationDistance;
	material.attenuationColor = attenuationColor;
	#ifdef USE_TRANSMISSIONMAP
		material.transmission *= texture2D( transmissionMap, vTransmissionMapUv ).r;
	#endif
	#ifdef USE_THICKNESSMAP
		material.thickness *= texture2D( thicknessMap, vThicknessMapUv ).g;
	#endif
	vec3 pos = vWorldPosition;
	vec3 v = normalize( cameraPosition - pos );
	vec3 n = inverseTransformDirection( normal, viewMatrix );
	vec4 transmitted = getIBLVolumeRefraction(
		n, v, material.roughness, material.diffuseColor, material.specularColor, material.specularF90,
		pos, modelMatrix, viewMatrix, projectionMatrix, material.dispersion, material.ior, material.thickness,
		material.attenuationColor, material.attenuationDistance );
	material.transmissionAlpha = mix( material.transmissionAlpha, transmitted.a, material.transmission );
	totalDiffuse = mix( totalDiffuse, transmitted.rgb, material.transmission );
#endif`,i1=`#ifdef USE_TRANSMISSION
	uniform float transmission;
	uniform float thickness;
	uniform float attenuationDistance;
	uniform vec3 attenuationColor;
	#ifdef USE_TRANSMISSIONMAP
		uniform sampler2D transmissionMap;
	#endif
	#ifdef USE_THICKNESSMAP
		uniform sampler2D thicknessMap;
	#endif
	uniform vec2 transmissionSamplerSize;
	uniform sampler2D transmissionSamplerMap;
	uniform mat4 modelMatrix;
	uniform mat4 projectionMatrix;
	varying vec3 vWorldPosition;
	float w0( float a ) {
		return ( 1.0 / 6.0 ) * ( a * ( a * ( - a + 3.0 ) - 3.0 ) + 1.0 );
	}
	float w1( float a ) {
		return ( 1.0 / 6.0 ) * ( a *  a * ( 3.0 * a - 6.0 ) + 4.0 );
	}
	float w2( float a ){
		return ( 1.0 / 6.0 ) * ( a * ( a * ( - 3.0 * a + 3.0 ) + 3.0 ) + 1.0 );
	}
	float w3( float a ) {
		return ( 1.0 / 6.0 ) * ( a * a * a );
	}
	float g0( float a ) {
		return w0( a ) + w1( a );
	}
	float g1( float a ) {
		return w2( a ) + w3( a );
	}
	float h0( float a ) {
		return - 1.0 + w1( a ) / ( w0( a ) + w1( a ) );
	}
	float h1( float a ) {
		return 1.0 + w3( a ) / ( w2( a ) + w3( a ) );
	}
	vec4 bicubic( sampler2D tex, vec2 uv, vec4 texelSize, float lod ) {
		uv = uv * texelSize.zw + 0.5;
		vec2 iuv = floor( uv );
		vec2 fuv = fract( uv );
		float g0x = g0( fuv.x );
		float g1x = g1( fuv.x );
		float h0x = h0( fuv.x );
		float h1x = h1( fuv.x );
		float h0y = h0( fuv.y );
		float h1y = h1( fuv.y );
		vec2 p0 = ( vec2( iuv.x + h0x, iuv.y + h0y ) - 0.5 ) * texelSize.xy;
		vec2 p1 = ( vec2( iuv.x + h1x, iuv.y + h0y ) - 0.5 ) * texelSize.xy;
		vec2 p2 = ( vec2( iuv.x + h0x, iuv.y + h1y ) - 0.5 ) * texelSize.xy;
		vec2 p3 = ( vec2( iuv.x + h1x, iuv.y + h1y ) - 0.5 ) * texelSize.xy;
		return g0( fuv.y ) * ( g0x * textureLod( tex, p0, lod ) + g1x * textureLod( tex, p1, lod ) ) +
			g1( fuv.y ) * ( g0x * textureLod( tex, p2, lod ) + g1x * textureLod( tex, p3, lod ) );
	}
	vec4 textureBicubic( sampler2D sampler, vec2 uv, float lod ) {
		vec2 fLodSize = vec2( textureSize( sampler, int( lod ) ) );
		vec2 cLodSize = vec2( textureSize( sampler, int( lod + 1.0 ) ) );
		vec2 fLodSizeInv = 1.0 / fLodSize;
		vec2 cLodSizeInv = 1.0 / cLodSize;
		vec4 fSample = bicubic( sampler, uv, vec4( fLodSizeInv, fLodSize ), floor( lod ) );
		vec4 cSample = bicubic( sampler, uv, vec4( cLodSizeInv, cLodSize ), ceil( lod ) );
		return mix( fSample, cSample, fract( lod ) );
	}
	vec3 getVolumeTransmissionRay( const in vec3 n, const in vec3 v, const in float thickness, const in float ior, const in mat4 modelMatrix ) {
		vec3 refractionVector = refract( - v, normalize( n ), 1.0 / ior );
		vec3 modelScale;
		modelScale.x = length( vec3( modelMatrix[ 0 ].xyz ) );
		modelScale.y = length( vec3( modelMatrix[ 1 ].xyz ) );
		modelScale.z = length( vec3( modelMatrix[ 2 ].xyz ) );
		return normalize( refractionVector ) * thickness * modelScale;
	}
	float applyIorToRoughness( const in float roughness, const in float ior ) {
		return roughness * clamp( ior * 2.0 - 2.0, 0.0, 1.0 );
	}
	vec4 getTransmissionSample( const in vec2 fragCoord, const in float roughness, const in float ior ) {
		float lod = log2( transmissionSamplerSize.x ) * applyIorToRoughness( roughness, ior );
		return textureBicubic( transmissionSamplerMap, fragCoord.xy, lod );
	}
	vec3 volumeAttenuation( const in float transmissionDistance, const in vec3 attenuationColor, const in float attenuationDistance ) {
		if ( isinf( attenuationDistance ) ) {
			return vec3( 1.0 );
		} else {
			vec3 attenuationCoefficient = -log( attenuationColor ) / attenuationDistance;
			vec3 transmittance = exp( - attenuationCoefficient * transmissionDistance );			return transmittance;
		}
	}
	vec4 getIBLVolumeRefraction( const in vec3 n, const in vec3 v, const in float roughness, const in vec3 diffuseColor,
		const in vec3 specularColor, const in float specularF90, const in vec3 position, const in mat4 modelMatrix,
		const in mat4 viewMatrix, const in mat4 projMatrix, const in float dispersion, const in float ior, const in float thickness,
		const in vec3 attenuationColor, const in float attenuationDistance ) {
		vec4 transmittedLight;
		vec3 transmittance;
		#ifdef USE_DISPERSION
			float halfSpread = ( ior - 1.0 ) * 0.025 * dispersion;
			vec3 iors = vec3( ior - halfSpread, ior, ior + halfSpread );
			for ( int i = 0; i < 3; i ++ ) {
				vec3 transmissionRay = getVolumeTransmissionRay( n, v, thickness, iors[ i ], modelMatrix );
				vec3 refractedRayExit = position + transmissionRay;
				vec4 ndcPos = projMatrix * viewMatrix * vec4( refractedRayExit, 1.0 );
				vec2 refractionCoords = ndcPos.xy / ndcPos.w;
				refractionCoords += 1.0;
				refractionCoords /= 2.0;
				vec4 transmissionSample = getTransmissionSample( refractionCoords, roughness, iors[ i ] );
				transmittedLight[ i ] = transmissionSample[ i ];
				transmittedLight.a += transmissionSample.a;
				transmittance[ i ] = diffuseColor[ i ] * volumeAttenuation( length( transmissionRay ), attenuationColor, attenuationDistance )[ i ];
			}
			transmittedLight.a /= 3.0;
		#else
			vec3 transmissionRay = getVolumeTransmissionRay( n, v, thickness, ior, modelMatrix );
			vec3 refractedRayExit = position + transmissionRay;
			vec4 ndcPos = projMatrix * viewMatrix * vec4( refractedRayExit, 1.0 );
			vec2 refractionCoords = ndcPos.xy / ndcPos.w;
			refractionCoords += 1.0;
			refractionCoords /= 2.0;
			transmittedLight = getTransmissionSample( refractionCoords, roughness, ior );
			transmittance = diffuseColor * volumeAttenuation( length( transmissionRay ), attenuationColor, attenuationDistance );
		#endif
		vec3 attenuatedColor = transmittance * transmittedLight.rgb;
		vec3 F = EnvironmentBRDF( n, v, specularColor, specularF90, roughness );
		float transmittanceFactor = ( transmittance.r + transmittance.g + transmittance.b ) / 3.0;
		return vec4( ( 1.0 - F ) * attenuatedColor, 1.0 - ( 1.0 - transmittedLight.a ) * transmittanceFactor );
	}
#endif`,s1=`#if defined( USE_UV ) || defined( USE_ANISOTROPY )
	varying vec2 vUv;
#endif
#ifdef USE_MAP
	varying vec2 vMapUv;
#endif
#ifdef USE_ALPHAMAP
	varying vec2 vAlphaMapUv;
#endif
#ifdef USE_LIGHTMAP
	varying vec2 vLightMapUv;
#endif
#ifdef USE_AOMAP
	varying vec2 vAoMapUv;
#endif
#ifdef USE_BUMPMAP
	varying vec2 vBumpMapUv;
#endif
#ifdef USE_NORMALMAP
	varying vec2 vNormalMapUv;
#endif
#ifdef USE_EMISSIVEMAP
	varying vec2 vEmissiveMapUv;
#endif
#ifdef USE_METALNESSMAP
	varying vec2 vMetalnessMapUv;
#endif
#ifdef USE_ROUGHNESSMAP
	varying vec2 vRoughnessMapUv;
#endif
#ifdef USE_ANISOTROPYMAP
	varying vec2 vAnisotropyMapUv;
#endif
#ifdef USE_CLEARCOATMAP
	varying vec2 vClearcoatMapUv;
#endif
#ifdef USE_CLEARCOAT_NORMALMAP
	varying vec2 vClearcoatNormalMapUv;
#endif
#ifdef USE_CLEARCOAT_ROUGHNESSMAP
	varying vec2 vClearcoatRoughnessMapUv;
#endif
#ifdef USE_IRIDESCENCEMAP
	varying vec2 vIridescenceMapUv;
#endif
#ifdef USE_IRIDESCENCE_THICKNESSMAP
	varying vec2 vIridescenceThicknessMapUv;
#endif
#ifdef USE_SHEEN_COLORMAP
	varying vec2 vSheenColorMapUv;
#endif
#ifdef USE_SHEEN_ROUGHNESSMAP
	varying vec2 vSheenRoughnessMapUv;
#endif
#ifdef USE_SPECULARMAP
	varying vec2 vSpecularMapUv;
#endif
#ifdef USE_SPECULAR_COLORMAP
	varying vec2 vSpecularColorMapUv;
#endif
#ifdef USE_SPECULAR_INTENSITYMAP
	varying vec2 vSpecularIntensityMapUv;
#endif
#ifdef USE_TRANSMISSIONMAP
	uniform mat3 transmissionMapTransform;
	varying vec2 vTransmissionMapUv;
#endif
#ifdef USE_THICKNESSMAP
	uniform mat3 thicknessMapTransform;
	varying vec2 vThicknessMapUv;
#endif`,o1=`#if defined( USE_UV ) || defined( USE_ANISOTROPY )
	varying vec2 vUv;
#endif
#ifdef USE_MAP
	uniform mat3 mapTransform;
	varying vec2 vMapUv;
#endif
#ifdef USE_ALPHAMAP
	uniform mat3 alphaMapTransform;
	varying vec2 vAlphaMapUv;
#endif
#ifdef USE_LIGHTMAP
	uniform mat3 lightMapTransform;
	varying vec2 vLightMapUv;
#endif
#ifdef USE_AOMAP
	uniform mat3 aoMapTransform;
	varying vec2 vAoMapUv;
#endif
#ifdef USE_BUMPMAP
	uniform mat3 bumpMapTransform;
	varying vec2 vBumpMapUv;
#endif
#ifdef USE_NORMALMAP
	uniform mat3 normalMapTransform;
	varying vec2 vNormalMapUv;
#endif
#ifdef USE_DISPLACEMENTMAP
	uniform mat3 displacementMapTransform;
	varying vec2 vDisplacementMapUv;
#endif
#ifdef USE_EMISSIVEMAP
	uniform mat3 emissiveMapTransform;
	varying vec2 vEmissiveMapUv;
#endif
#ifdef USE_METALNESSMAP
	uniform mat3 metalnessMapTransform;
	varying vec2 vMetalnessMapUv;
#endif
#ifdef USE_ROUGHNESSMAP
	uniform mat3 roughnessMapTransform;
	varying vec2 vRoughnessMapUv;
#endif
#ifdef USE_ANISOTROPYMAP
	uniform mat3 anisotropyMapTransform;
	varying vec2 vAnisotropyMapUv;
#endif
#ifdef USE_CLEARCOATMAP
	uniform mat3 clearcoatMapTransform;
	varying vec2 vClearcoatMapUv;
#endif
#ifdef USE_CLEARCOAT_NORMALMAP
	uniform mat3 clearcoatNormalMapTransform;
	varying vec2 vClearcoatNormalMapUv;
#endif
#ifdef USE_CLEARCOAT_ROUGHNESSMAP
	uniform mat3 clearcoatRoughnessMapTransform;
	varying vec2 vClearcoatRoughnessMapUv;
#endif
#ifdef USE_SHEEN_COLORMAP
	uniform mat3 sheenColorMapTransform;
	varying vec2 vSheenColorMapUv;
#endif
#ifdef USE_SHEEN_ROUGHNESSMAP
	uniform mat3 sheenRoughnessMapTransform;
	varying vec2 vSheenRoughnessMapUv;
#endif
#ifdef USE_IRIDESCENCEMAP
	uniform mat3 iridescenceMapTransform;
	varying vec2 vIridescenceMapUv;
#endif
#ifdef USE_IRIDESCENCE_THICKNESSMAP
	uniform mat3 iridescenceThicknessMapTransform;
	varying vec2 vIridescenceThicknessMapUv;
#endif
#ifdef USE_SPECULARMAP
	uniform mat3 specularMapTransform;
	varying vec2 vSpecularMapUv;
#endif
#ifdef USE_SPECULAR_COLORMAP
	uniform mat3 specularColorMapTransform;
	varying vec2 vSpecularColorMapUv;
#endif
#ifdef USE_SPECULAR_INTENSITYMAP
	uniform mat3 specularIntensityMapTransform;
	varying vec2 vSpecularIntensityMapUv;
#endif
#ifdef USE_TRANSMISSIONMAP
	uniform mat3 transmissionMapTransform;
	varying vec2 vTransmissionMapUv;
#endif
#ifdef USE_THICKNESSMAP
	uniform mat3 thicknessMapTransform;
	varying vec2 vThicknessMapUv;
#endif`,r1=`#if defined( USE_UV ) || defined( USE_ANISOTROPY )
	vUv = vec3( uv, 1 ).xy;
#endif
#ifdef USE_MAP
	vMapUv = ( mapTransform * vec3( MAP_UV, 1 ) ).xy;
#endif
#ifdef USE_ALPHAMAP
	vAlphaMapUv = ( alphaMapTransform * vec3( ALPHAMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_LIGHTMAP
	vLightMapUv = ( lightMapTransform * vec3( LIGHTMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_AOMAP
	vAoMapUv = ( aoMapTransform * vec3( AOMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_BUMPMAP
	vBumpMapUv = ( bumpMapTransform * vec3( BUMPMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_NORMALMAP
	vNormalMapUv = ( normalMapTransform * vec3( NORMALMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_DISPLACEMENTMAP
	vDisplacementMapUv = ( displacementMapTransform * vec3( DISPLACEMENTMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_EMISSIVEMAP
	vEmissiveMapUv = ( emissiveMapTransform * vec3( EMISSIVEMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_METALNESSMAP
	vMetalnessMapUv = ( metalnessMapTransform * vec3( METALNESSMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_ROUGHNESSMAP
	vRoughnessMapUv = ( roughnessMapTransform * vec3( ROUGHNESSMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_ANISOTROPYMAP
	vAnisotropyMapUv = ( anisotropyMapTransform * vec3( ANISOTROPYMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_CLEARCOATMAP
	vClearcoatMapUv = ( clearcoatMapTransform * vec3( CLEARCOATMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_CLEARCOAT_NORMALMAP
	vClearcoatNormalMapUv = ( clearcoatNormalMapTransform * vec3( CLEARCOAT_NORMALMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_CLEARCOAT_ROUGHNESSMAP
	vClearcoatRoughnessMapUv = ( clearcoatRoughnessMapTransform * vec3( CLEARCOAT_ROUGHNESSMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_IRIDESCENCEMAP
	vIridescenceMapUv = ( iridescenceMapTransform * vec3( IRIDESCENCEMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_IRIDESCENCE_THICKNESSMAP
	vIridescenceThicknessMapUv = ( iridescenceThicknessMapTransform * vec3( IRIDESCENCE_THICKNESSMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_SHEEN_COLORMAP
	vSheenColorMapUv = ( sheenColorMapTransform * vec3( SHEEN_COLORMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_SHEEN_ROUGHNESSMAP
	vSheenRoughnessMapUv = ( sheenRoughnessMapTransform * vec3( SHEEN_ROUGHNESSMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_SPECULARMAP
	vSpecularMapUv = ( specularMapTransform * vec3( SPECULARMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_SPECULAR_COLORMAP
	vSpecularColorMapUv = ( specularColorMapTransform * vec3( SPECULAR_COLORMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_SPECULAR_INTENSITYMAP
	vSpecularIntensityMapUv = ( specularIntensityMapTransform * vec3( SPECULAR_INTENSITYMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_TRANSMISSIONMAP
	vTransmissionMapUv = ( transmissionMapTransform * vec3( TRANSMISSIONMAP_UV, 1 ) ).xy;
#endif
#ifdef USE_THICKNESSMAP
	vThicknessMapUv = ( thicknessMapTransform * vec3( THICKNESSMAP_UV, 1 ) ).xy;
#endif`,a1=`#if defined( USE_ENVMAP ) || defined( DISTANCE ) || defined ( USE_SHADOWMAP ) || defined ( USE_TRANSMISSION ) || NUM_SPOT_LIGHT_COORDS > 0
	vec4 worldPosition = vec4( transformed, 1.0 );
	#ifdef USE_BATCHING
		worldPosition = batchingMatrix * worldPosition;
	#endif
	#ifdef USE_INSTANCING
		worldPosition = instanceMatrix * worldPosition;
	#endif
	worldPosition = modelMatrix * worldPosition;
#endif`;const c1=`varying vec2 vUv;
uniform mat3 uvTransform;
void main() {
	vUv = ( uvTransform * vec3( uv, 1 ) ).xy;
	gl_Position = vec4( position.xy, 1.0, 1.0 );
}`,l1=`uniform sampler2D t2D;
uniform float backgroundIntensity;
varying vec2 vUv;
void main() {
	vec4 texColor = texture2D( t2D, vUv );
	#ifdef DECODE_VIDEO_TEXTURE
		texColor = vec4( mix( pow( texColor.rgb * 0.9478672986 + vec3( 0.0521327014 ), vec3( 2.4 ) ), texColor.rgb * 0.0773993808, vec3( lessThanEqual( texColor.rgb, vec3( 0.04045 ) ) ) ), texColor.w );
	#endif
	texColor.rgb *= backgroundIntensity;
	gl_FragColor = texColor;
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
}`,u1=`varying vec3 vWorldDirection;
#include <common>
void main() {
	vWorldDirection = transformDirection( position, modelMatrix );
	#include <begin_vertex>
	#include <project_vertex>
	gl_Position.z = gl_Position.w;
}`,d1=`#ifdef ENVMAP_TYPE_CUBE
	uniform samplerCube envMap;
#elif defined( ENVMAP_TYPE_CUBE_UV )
	uniform sampler2D envMap;
#endif
uniform float flipEnvMap;
uniform float backgroundBlurriness;
uniform float backgroundIntensity;
uniform mat3 backgroundRotation;
varying vec3 vWorldDirection;
#include <cube_uv_reflection_fragment>
void main() {
	#ifdef ENVMAP_TYPE_CUBE
		vec4 texColor = textureCube( envMap, backgroundRotation * vec3( flipEnvMap * vWorldDirection.x, vWorldDirection.yz ) );
	#elif defined( ENVMAP_TYPE_CUBE_UV )
		vec4 texColor = textureCubeUV( envMap, backgroundRotation * vWorldDirection, backgroundBlurriness );
	#else
		vec4 texColor = vec4( 0.0, 0.0, 0.0, 1.0 );
	#endif
	texColor.rgb *= backgroundIntensity;
	gl_FragColor = texColor;
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
}`,h1=`varying vec3 vWorldDirection;
#include <common>
void main() {
	vWorldDirection = transformDirection( position, modelMatrix );
	#include <begin_vertex>
	#include <project_vertex>
	gl_Position.z = gl_Position.w;
}`,f1=`uniform samplerCube tCube;
uniform float tFlip;
uniform float opacity;
varying vec3 vWorldDirection;
void main() {
	vec4 texColor = textureCube( tCube, vec3( tFlip * vWorldDirection.x, vWorldDirection.yz ) );
	gl_FragColor = texColor;
	gl_FragColor.a *= opacity;
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
}`,p1=`#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
varying vec2 vHighPrecisionZW;
void main() {
	#include <uv_vertex>
	#include <batching_vertex>
	#include <skinbase_vertex>
	#include <morphinstance_vertex>
	#ifdef USE_DISPLACEMENTMAP
		#include <beginnormal_vertex>
		#include <morphnormal_vertex>
		#include <skinnormal_vertex>
	#endif
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	vHighPrecisionZW = gl_Position.zw;
}`,m1=`#if DEPTH_PACKING == 3200
	uniform float opacity;
#endif
#include <common>
#include <packing>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
varying vec2 vHighPrecisionZW;
void main() {
	vec4 diffuseColor = vec4( 1.0 );
	#include <clipping_planes_fragment>
	#if DEPTH_PACKING == 3200
		diffuseColor.a = opacity;
	#endif
	#include <map_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <logdepthbuf_fragment>
	float fragCoordZ = 0.5 * vHighPrecisionZW[0] / vHighPrecisionZW[1] + 0.5;
	#if DEPTH_PACKING == 3200
		gl_FragColor = vec4( vec3( 1.0 - fragCoordZ ), opacity );
	#elif DEPTH_PACKING == 3201
		gl_FragColor = packDepthToRGBA( fragCoordZ );
	#elif DEPTH_PACKING == 3202
		gl_FragColor = vec4( packDepthToRGB( fragCoordZ ), 1.0 );
	#elif DEPTH_PACKING == 3203
		gl_FragColor = vec4( packDepthToRG( fragCoordZ ), 0.0, 1.0 );
	#endif
}`,g1=`#define DISTANCE
varying vec3 vWorldPosition;
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <batching_vertex>
	#include <skinbase_vertex>
	#include <morphinstance_vertex>
	#ifdef USE_DISPLACEMENTMAP
		#include <beginnormal_vertex>
		#include <morphnormal_vertex>
		#include <skinnormal_vertex>
	#endif
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <worldpos_vertex>
	#include <clipping_planes_vertex>
	vWorldPosition = worldPosition.xyz;
}`,_1=`#define DISTANCE
uniform vec3 referencePosition;
uniform float nearDistance;
uniform float farDistance;
varying vec3 vWorldPosition;
#include <common>
#include <packing>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <clipping_planes_pars_fragment>
void main () {
	vec4 diffuseColor = vec4( 1.0 );
	#include <clipping_planes_fragment>
	#include <map_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	float dist = length( vWorldPosition - referencePosition );
	dist = ( dist - nearDistance ) / ( farDistance - nearDistance );
	dist = saturate( dist );
	gl_FragColor = packDepthToRGBA( dist );
}`,v1=`varying vec3 vWorldDirection;
#include <common>
void main() {
	vWorldDirection = transformDirection( position, modelMatrix );
	#include <begin_vertex>
	#include <project_vertex>
}`,x1=`uniform sampler2D tEquirect;
varying vec3 vWorldDirection;
#include <common>
void main() {
	vec3 direction = normalize( vWorldDirection );
	vec2 sampleUV = equirectUv( direction );
	gl_FragColor = texture2D( tEquirect, sampleUV );
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
}`,M1=`uniform float scale;
attribute float lineDistance;
varying float vLineDistance;
#include <common>
#include <uv_pars_vertex>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <morphtarget_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	vLineDistance = scale * lineDistance;
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	#include <fog_vertex>
}`,S1=`uniform vec3 diffuse;
uniform float opacity;
uniform float dashSize;
uniform float totalSize;
varying float vLineDistance;
#include <common>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <fog_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	if ( mod( vLineDistance, totalSize ) > dashSize ) {
		discard;
	}
	vec3 outgoingLight = vec3( 0.0 );
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	outgoingLight = diffuseColor.rgb;
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
}`,y1=`#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <envmap_pars_vertex>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <batching_vertex>
	#if defined ( USE_ENVMAP ) || defined ( USE_SKINNING )
		#include <beginnormal_vertex>
		#include <morphnormal_vertex>
		#include <skinbase_vertex>
		#include <skinnormal_vertex>
		#include <defaultnormal_vertex>
	#endif
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	#include <worldpos_vertex>
	#include <envmap_vertex>
	#include <fog_vertex>
}`,T1=`uniform vec3 diffuse;
uniform float opacity;
#ifndef FLAT_SHADED
	varying vec3 vNormal;
#endif
#include <common>
#include <dithering_pars_fragment>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <aomap_pars_fragment>
#include <lightmap_pars_fragment>
#include <envmap_common_pars_fragment>
#include <envmap_pars_fragment>
#include <fog_pars_fragment>
#include <specularmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <specularmap_fragment>
	ReflectedLight reflectedLight = ReflectedLight( vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ) );
	#ifdef USE_LIGHTMAP
		vec4 lightMapTexel = texture2D( lightMap, vLightMapUv );
		reflectedLight.indirectDiffuse += lightMapTexel.rgb * lightMapIntensity * RECIPROCAL_PI;
	#else
		reflectedLight.indirectDiffuse += vec3( 1.0 );
	#endif
	#include <aomap_fragment>
	reflectedLight.indirectDiffuse *= diffuseColor.rgb;
	vec3 outgoingLight = reflectedLight.indirectDiffuse;
	#include <envmap_fragment>
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
	#include <dithering_fragment>
}`,E1=`#define LAMBERT
varying vec3 vViewPosition;
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <envmap_pars_vertex>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <normal_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <shadowmap_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <normal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	vViewPosition = - mvPosition.xyz;
	#include <worldpos_vertex>
	#include <envmap_vertex>
	#include <shadowmap_vertex>
	#include <fog_vertex>
}`,A1=`#define LAMBERT
uniform vec3 diffuse;
uniform vec3 emissive;
uniform float opacity;
#include <common>
#include <packing>
#include <dithering_pars_fragment>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <aomap_pars_fragment>
#include <lightmap_pars_fragment>
#include <emissivemap_pars_fragment>
#include <envmap_common_pars_fragment>
#include <envmap_pars_fragment>
#include <fog_pars_fragment>
#include <bsdfs>
#include <lights_pars_begin>
#include <normal_pars_fragment>
#include <lights_lambert_pars_fragment>
#include <shadowmap_pars_fragment>
#include <bumpmap_pars_fragment>
#include <normalmap_pars_fragment>
#include <specularmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	ReflectedLight reflectedLight = ReflectedLight( vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ) );
	vec3 totalEmissiveRadiance = emissive;
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <specularmap_fragment>
	#include <normal_fragment_begin>
	#include <normal_fragment_maps>
	#include <emissivemap_fragment>
	#include <lights_lambert_fragment>
	#include <lights_fragment_begin>
	#include <lights_fragment_maps>
	#include <lights_fragment_end>
	#include <aomap_fragment>
	vec3 outgoingLight = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse + totalEmissiveRadiance;
	#include <envmap_fragment>
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
	#include <dithering_fragment>
}`,R1=`#define MATCAP
varying vec3 vViewPosition;
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <color_pars_vertex>
#include <displacementmap_pars_vertex>
#include <fog_pars_vertex>
#include <normal_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <normal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	#include <fog_vertex>
	vViewPosition = - mvPosition.xyz;
}`,b1=`#define MATCAP
uniform vec3 diffuse;
uniform float opacity;
uniform sampler2D matcap;
varying vec3 vViewPosition;
#include <common>
#include <dithering_pars_fragment>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <fog_pars_fragment>
#include <normal_pars_fragment>
#include <bumpmap_pars_fragment>
#include <normalmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <normal_fragment_begin>
	#include <normal_fragment_maps>
	vec3 viewDir = normalize( vViewPosition );
	vec3 x = normalize( vec3( viewDir.z, 0.0, - viewDir.x ) );
	vec3 y = cross( viewDir, x );
	vec2 uv = vec2( dot( x, normal ), dot( y, normal ) ) * 0.495 + 0.5;
	#ifdef USE_MATCAP
		vec4 matcapColor = texture2D( matcap, uv );
	#else
		vec4 matcapColor = vec4( vec3( mix( 0.2, 0.8, uv.y ) ), 1.0 );
	#endif
	vec3 outgoingLight = diffuseColor.rgb * matcapColor.rgb;
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
	#include <dithering_fragment>
}`,C1=`#define NORMAL
#if defined( FLAT_SHADED ) || defined( USE_BUMPMAP ) || defined( USE_NORMALMAP_TANGENTSPACE )
	varying vec3 vViewPosition;
#endif
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <normal_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphinstance_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <normal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
#if defined( FLAT_SHADED ) || defined( USE_BUMPMAP ) || defined( USE_NORMALMAP_TANGENTSPACE )
	vViewPosition = - mvPosition.xyz;
#endif
}`,w1=`#define NORMAL
uniform float opacity;
#if defined( FLAT_SHADED ) || defined( USE_BUMPMAP ) || defined( USE_NORMALMAP_TANGENTSPACE )
	varying vec3 vViewPosition;
#endif
#include <packing>
#include <uv_pars_fragment>
#include <normal_pars_fragment>
#include <bumpmap_pars_fragment>
#include <normalmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( 0.0, 0.0, 0.0, opacity );
	#include <clipping_planes_fragment>
	#include <logdepthbuf_fragment>
	#include <normal_fragment_begin>
	#include <normal_fragment_maps>
	gl_FragColor = vec4( packNormalToRGB( normal ), diffuseColor.a );
	#ifdef OPAQUE
		gl_FragColor.a = 1.0;
	#endif
}`,L1=`#define PHONG
varying vec3 vViewPosition;
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <envmap_pars_vertex>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <normal_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <shadowmap_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphcolor_vertex>
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphinstance_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <normal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	vViewPosition = - mvPosition.xyz;
	#include <worldpos_vertex>
	#include <envmap_vertex>
	#include <shadowmap_vertex>
	#include <fog_vertex>
}`,P1=`#define PHONG
uniform vec3 diffuse;
uniform vec3 emissive;
uniform vec3 specular;
uniform float shininess;
uniform float opacity;
#include <common>
#include <packing>
#include <dithering_pars_fragment>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <aomap_pars_fragment>
#include <lightmap_pars_fragment>
#include <emissivemap_pars_fragment>
#include <envmap_common_pars_fragment>
#include <envmap_pars_fragment>
#include <fog_pars_fragment>
#include <bsdfs>
#include <lights_pars_begin>
#include <normal_pars_fragment>
#include <lights_phong_pars_fragment>
#include <shadowmap_pars_fragment>
#include <bumpmap_pars_fragment>
#include <normalmap_pars_fragment>
#include <specularmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	ReflectedLight reflectedLight = ReflectedLight( vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ) );
	vec3 totalEmissiveRadiance = emissive;
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <specularmap_fragment>
	#include <normal_fragment_begin>
	#include <normal_fragment_maps>
	#include <emissivemap_fragment>
	#include <lights_phong_fragment>
	#include <lights_fragment_begin>
	#include <lights_fragment_maps>
	#include <lights_fragment_end>
	#include <aomap_fragment>
	vec3 outgoingLight = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse + reflectedLight.directSpecular + reflectedLight.indirectSpecular + totalEmissiveRadiance;
	#include <envmap_fragment>
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
	#include <dithering_fragment>
}`,I1=`#define STANDARD
varying vec3 vViewPosition;
#ifdef USE_TRANSMISSION
	varying vec3 vWorldPosition;
#endif
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <normal_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <shadowmap_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <normal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	vViewPosition = - mvPosition.xyz;
	#include <worldpos_vertex>
	#include <shadowmap_vertex>
	#include <fog_vertex>
#ifdef USE_TRANSMISSION
	vWorldPosition = worldPosition.xyz;
#endif
}`,D1=`#define STANDARD
#ifdef PHYSICAL
	#define IOR
	#define USE_SPECULAR
#endif
uniform vec3 diffuse;
uniform vec3 emissive;
uniform float roughness;
uniform float metalness;
uniform float opacity;
#ifdef IOR
	uniform float ior;
#endif
#ifdef USE_SPECULAR
	uniform float specularIntensity;
	uniform vec3 specularColor;
	#ifdef USE_SPECULAR_COLORMAP
		uniform sampler2D specularColorMap;
	#endif
	#ifdef USE_SPECULAR_INTENSITYMAP
		uniform sampler2D specularIntensityMap;
	#endif
#endif
#ifdef USE_CLEARCOAT
	uniform float clearcoat;
	uniform float clearcoatRoughness;
#endif
#ifdef USE_DISPERSION
	uniform float dispersion;
#endif
#ifdef USE_IRIDESCENCE
	uniform float iridescence;
	uniform float iridescenceIOR;
	uniform float iridescenceThicknessMinimum;
	uniform float iridescenceThicknessMaximum;
#endif
#ifdef USE_SHEEN
	uniform vec3 sheenColor;
	uniform float sheenRoughness;
	#ifdef USE_SHEEN_COLORMAP
		uniform sampler2D sheenColorMap;
	#endif
	#ifdef USE_SHEEN_ROUGHNESSMAP
		uniform sampler2D sheenRoughnessMap;
	#endif
#endif
#ifdef USE_ANISOTROPY
	uniform vec2 anisotropyVector;
	#ifdef USE_ANISOTROPYMAP
		uniform sampler2D anisotropyMap;
	#endif
#endif
varying vec3 vViewPosition;
#include <common>
#include <packing>
#include <dithering_pars_fragment>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <aomap_pars_fragment>
#include <lightmap_pars_fragment>
#include <emissivemap_pars_fragment>
#include <iridescence_fragment>
#include <cube_uv_reflection_fragment>
#include <envmap_common_pars_fragment>
#include <envmap_physical_pars_fragment>
#include <fog_pars_fragment>
#include <lights_pars_begin>
#include <normal_pars_fragment>
#include <lights_physical_pars_fragment>
#include <transmission_pars_fragment>
#include <shadowmap_pars_fragment>
#include <bumpmap_pars_fragment>
#include <normalmap_pars_fragment>
#include <clearcoat_pars_fragment>
#include <iridescence_pars_fragment>
#include <roughnessmap_pars_fragment>
#include <metalnessmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	ReflectedLight reflectedLight = ReflectedLight( vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ) );
	vec3 totalEmissiveRadiance = emissive;
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <roughnessmap_fragment>
	#include <metalnessmap_fragment>
	#include <normal_fragment_begin>
	#include <normal_fragment_maps>
	#include <clearcoat_normal_fragment_begin>
	#include <clearcoat_normal_fragment_maps>
	#include <emissivemap_fragment>
	#include <lights_physical_fragment>
	#include <lights_fragment_begin>
	#include <lights_fragment_maps>
	#include <lights_fragment_end>
	#include <aomap_fragment>
	vec3 totalDiffuse = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse;
	vec3 totalSpecular = reflectedLight.directSpecular + reflectedLight.indirectSpecular;
	#include <transmission_fragment>
	vec3 outgoingLight = totalDiffuse + totalSpecular + totalEmissiveRadiance;
	#ifdef USE_SHEEN
		float sheenEnergyComp = 1.0 - 0.157 * max3( material.sheenColor );
		outgoingLight = outgoingLight * sheenEnergyComp + sheenSpecularDirect + sheenSpecularIndirect;
	#endif
	#ifdef USE_CLEARCOAT
		float dotNVcc = saturate( dot( geometryClearcoatNormal, geometryViewDir ) );
		vec3 Fcc = F_Schlick( material.clearcoatF0, material.clearcoatF90, dotNVcc );
		outgoingLight = outgoingLight * ( 1.0 - material.clearcoat * Fcc ) + ( clearcoatSpecularDirect + clearcoatSpecularIndirect ) * material.clearcoat;
	#endif
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
	#include <dithering_fragment>
}`,U1=`#define TOON
varying vec3 vViewPosition;
#include <common>
#include <batching_pars_vertex>
#include <uv_pars_vertex>
#include <displacementmap_pars_vertex>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <normal_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <shadowmap_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <normal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <displacementmap_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	vViewPosition = - mvPosition.xyz;
	#include <worldpos_vertex>
	#include <shadowmap_vertex>
	#include <fog_vertex>
}`,B1=`#define TOON
uniform vec3 diffuse;
uniform vec3 emissive;
uniform float opacity;
#include <common>
#include <packing>
#include <dithering_pars_fragment>
#include <color_pars_fragment>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <aomap_pars_fragment>
#include <lightmap_pars_fragment>
#include <emissivemap_pars_fragment>
#include <gradientmap_pars_fragment>
#include <fog_pars_fragment>
#include <bsdfs>
#include <lights_pars_begin>
#include <normal_pars_fragment>
#include <lights_toon_pars_fragment>
#include <shadowmap_pars_fragment>
#include <bumpmap_pars_fragment>
#include <normalmap_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	ReflectedLight reflectedLight = ReflectedLight( vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ) );
	vec3 totalEmissiveRadiance = emissive;
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <color_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	#include <normal_fragment_begin>
	#include <normal_fragment_maps>
	#include <emissivemap_fragment>
	#include <lights_toon_fragment>
	#include <lights_fragment_begin>
	#include <lights_fragment_maps>
	#include <lights_fragment_end>
	#include <aomap_fragment>
	vec3 outgoingLight = reflectedLight.directDiffuse + reflectedLight.indirectDiffuse + totalEmissiveRadiance;
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
	#include <dithering_fragment>
}`,N1=`uniform float size;
uniform float scale;
#include <common>
#include <color_pars_vertex>
#include <fog_pars_vertex>
#include <morphtarget_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
#ifdef USE_POINTS_UV
	varying vec2 vUv;
	uniform mat3 uvTransform;
#endif
void main() {
	#ifdef USE_POINTS_UV
		vUv = ( uvTransform * vec3( uv, 1 ) ).xy;
	#endif
	#include <color_vertex>
	#include <morphinstance_vertex>
	#include <morphcolor_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <project_vertex>
	gl_PointSize = size;
	#ifdef USE_SIZEATTENUATION
		bool isPerspective = isPerspectiveMatrix( projectionMatrix );
		if ( isPerspective ) gl_PointSize *= ( scale / - mvPosition.z );
	#endif
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	#include <worldpos_vertex>
	#include <fog_vertex>
}`,F1=`uniform vec3 diffuse;
uniform float opacity;
#include <common>
#include <color_pars_fragment>
#include <map_particle_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <fog_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	vec3 outgoingLight = vec3( 0.0 );
	#include <logdepthbuf_fragment>
	#include <map_particle_fragment>
	#include <color_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	outgoingLight = diffuseColor.rgb;
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
	#include <premultiplied_alpha_fragment>
}`,G1=`#include <common>
#include <batching_pars_vertex>
#include <fog_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <shadowmap_pars_vertex>
void main() {
	#include <batching_vertex>
	#include <beginnormal_vertex>
	#include <morphinstance_vertex>
	#include <morphnormal_vertex>
	#include <skinbase_vertex>
	#include <skinnormal_vertex>
	#include <defaultnormal_vertex>
	#include <begin_vertex>
	#include <morphtarget_vertex>
	#include <skinning_vertex>
	#include <project_vertex>
	#include <logdepthbuf_vertex>
	#include <worldpos_vertex>
	#include <shadowmap_vertex>
	#include <fog_vertex>
}`,O1=`uniform vec3 color;
uniform float opacity;
#include <common>
#include <packing>
#include <fog_pars_fragment>
#include <bsdfs>
#include <lights_pars_begin>
#include <logdepthbuf_pars_fragment>
#include <shadowmap_pars_fragment>
#include <shadowmask_pars_fragment>
void main() {
	#include <logdepthbuf_fragment>
	gl_FragColor = vec4( color, opacity * ( 1.0 - getShadowMask() ) );
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
}`,z1=`uniform float rotation;
uniform vec2 center;
#include <common>
#include <uv_pars_vertex>
#include <fog_pars_vertex>
#include <logdepthbuf_pars_vertex>
#include <clipping_planes_pars_vertex>
void main() {
	#include <uv_vertex>
	vec4 mvPosition = modelViewMatrix[ 3 ];
	vec2 scale = vec2( length( modelMatrix[ 0 ].xyz ), length( modelMatrix[ 1 ].xyz ) );
	#ifndef USE_SIZEATTENUATION
		bool isPerspective = isPerspectiveMatrix( projectionMatrix );
		if ( isPerspective ) scale *= - mvPosition.z;
	#endif
	vec2 alignedPosition = ( position.xy - ( center - vec2( 0.5 ) ) ) * scale;
	vec2 rotatedPosition;
	rotatedPosition.x = cos( rotation ) * alignedPosition.x - sin( rotation ) * alignedPosition.y;
	rotatedPosition.y = sin( rotation ) * alignedPosition.x + cos( rotation ) * alignedPosition.y;
	mvPosition.xy += rotatedPosition;
	gl_Position = projectionMatrix * mvPosition;
	#include <logdepthbuf_vertex>
	#include <clipping_planes_vertex>
	#include <fog_vertex>
}`,H1=`uniform vec3 diffuse;
uniform float opacity;
#include <common>
#include <uv_pars_fragment>
#include <map_pars_fragment>
#include <alphamap_pars_fragment>
#include <alphatest_pars_fragment>
#include <alphahash_pars_fragment>
#include <fog_pars_fragment>
#include <logdepthbuf_pars_fragment>
#include <clipping_planes_pars_fragment>
void main() {
	vec4 diffuseColor = vec4( diffuse, opacity );
	#include <clipping_planes_fragment>
	vec3 outgoingLight = vec3( 0.0 );
	#include <logdepthbuf_fragment>
	#include <map_fragment>
	#include <alphamap_fragment>
	#include <alphatest_fragment>
	#include <alphahash_fragment>
	outgoingLight = diffuseColor.rgb;
	#include <opaque_fragment>
	#include <tonemapping_fragment>
	#include <colorspace_fragment>
	#include <fog_fragment>
}`,re={alphahash_fragment:lp,alphahash_pars_fragment:up,alphamap_fragment:dp,alphamap_pars_fragment:hp,alphatest_fragment:fp,alphatest_pars_fragment:pp,aomap_fragment:mp,aomap_pars_fragment:gp,batching_pars_vertex:_p,batching_vertex:vp,begin_vertex:xp,beginnormal_vertex:Mp,bsdfs:Sp,iridescence_fragment:yp,bumpmap_pars_fragment:Tp,clipping_planes_fragment:Ep,clipping_planes_pars_fragment:Ap,clipping_planes_pars_vertex:Rp,clipping_planes_vertex:bp,color_fragment:Cp,color_pars_fragment:wp,color_pars_vertex:Lp,color_vertex:Pp,common:Ip,cube_uv_reflection_fragment:Dp,defaultnormal_vertex:Up,displacementmap_pars_vertex:Bp,displacementmap_vertex:Np,emissivemap_fragment:Fp,emissivemap_pars_fragment:Gp,colorspace_fragment:Op,colorspace_pars_fragment:zp,envmap_fragment:Hp,envmap_common_pars_fragment:kp,envmap_pars_fragment:Vp,envmap_pars_vertex:Wp,envmap_physical_pars_fragment:em,envmap_vertex:Yp,fog_vertex:Kp,fog_pars_vertex:Xp,fog_fragment:qp,fog_pars_fragment:$p,gradientmap_pars_fragment:Zp,lightmap_pars_fragment:Qp,lights_lambert_fragment:jp,lights_lambert_pars_fragment:Jp,lights_pars_begin:tm,lights_toon_fragment:nm,lights_toon_pars_fragment:im,lights_phong_fragment:sm,lights_phong_pars_fragment:om,lights_physical_fragment:rm,lights_physical_pars_fragment:am,lights_fragment_begin:cm,lights_fragment_maps:lm,lights_fragment_end:um,logdepthbuf_fragment:dm,logdepthbuf_pars_fragment:hm,logdepthbuf_pars_vertex:fm,logdepthbuf_vertex:pm,map_fragment:mm,map_pars_fragment:gm,map_particle_fragment:_m,map_particle_pars_fragment:vm,metalnessmap_fragment:xm,metalnessmap_pars_fragment:Mm,morphinstance_vertex:Sm,morphcolor_vertex:ym,morphnormal_vertex:Tm,morphtarget_pars_vertex:Em,morphtarget_vertex:Am,normal_fragment_begin:Rm,normal_fragment_maps:bm,normal_pars_fragment:Cm,normal_pars_vertex:wm,normal_vertex:Lm,normalmap_pars_fragment:Pm,clearcoat_normal_fragment_begin:Im,clearcoat_normal_fragment_maps:Dm,clearcoat_pars_fragment:Um,iridescence_pars_fragment:Bm,opaque_fragment:Nm,packing:Fm,premultiplied_alpha_fragment:Gm,project_vertex:Om,dithering_fragment:zm,dithering_pars_fragment:Hm,roughnessmap_fragment:km,roughnessmap_pars_fragment:Vm,shadowmap_pars_fragment:Wm,shadowmap_pars_vertex:Ym,shadowmap_vertex:Km,shadowmask_pars_fragment:Xm,skinbase_vertex:qm,skinning_pars_vertex:$m,skinning_vertex:Zm,skinnormal_vertex:Qm,specularmap_fragment:jm,specularmap_pars_fragment:Jm,tonemapping_fragment:t1,tonemapping_pars_fragment:e1,transmission_fragment:n1,transmission_pars_fragment:i1,uv_pars_fragment:s1,uv_pars_vertex:o1,uv_vertex:r1,worldpos_vertex:a1,background_vert:c1,background_frag:l1,backgroundCube_vert:u1,backgroundCube_frag:d1,cube_vert:h1,cube_frag:f1,depth_vert:p1,depth_frag:m1,distanceRGBA_vert:g1,distanceRGBA_frag:_1,equirect_vert:v1,equirect_frag:x1,linedashed_vert:M1,linedashed_frag:S1,meshbasic_vert:y1,meshbasic_frag:T1,meshlambert_vert:E1,meshlambert_frag:A1,meshmatcap_vert:R1,meshmatcap_frag:b1,meshnormal_vert:C1,meshnormal_frag:w1,meshphong_vert:L1,meshphong_frag:P1,meshphysical_vert:I1,meshphysical_frag:D1,meshtoon_vert:U1,meshtoon_frag:B1,points_vert:N1,points_frag:F1,shadow_vert:G1,shadow_frag:O1,sprite_vert:z1,sprite_frag:H1},It={common:{diffuse:{value:new zt(16777215)},opacity:{value:1},map:{value:null},mapTransform:{value:new ie},alphaMap:{value:null},alphaMapTransform:{value:new ie},alphaTest:{value:0}},specularmap:{specularMap:{value:null},specularMapTransform:{value:new ie}},envmap:{envMap:{value:null},envMapRotation:{value:new ie},flipEnvMap:{value:-1},reflectivity:{value:1},ior:{value:1.5},refractionRatio:{value:.98}},aomap:{aoMap:{value:null},aoMapIntensity:{value:1},aoMapTransform:{value:new ie}},lightmap:{lightMap:{value:null},lightMapIntensity:{value:1},lightMapTransform:{value:new ie}},bumpmap:{bumpMap:{value:null},bumpMapTransform:{value:new ie},bumpScale:{value:1}},normalmap:{normalMap:{value:null},normalMapTransform:{value:new ie},normalScale:{value:new bt(1,1)}},displacementmap:{displacementMap:{value:null},displacementMapTransform:{value:new ie},displacementScale:{value:1},displacementBias:{value:0}},emissivemap:{emissiveMap:{value:null},emissiveMapTransform:{value:new ie}},metalnessmap:{metalnessMap:{value:null},metalnessMapTransform:{value:new ie}},roughnessmap:{roughnessMap:{value:null},roughnessMapTransform:{value:new ie}},gradientmap:{gradientMap:{value:null}},fog:{fogDensity:{value:25e-5},fogNear:{value:1},fogFar:{value:2e3},fogColor:{value:new zt(16777215)}},lights:{ambientLightColor:{value:[]},lightProbe:{value:[]},directionalLights:{value:[],properties:{direction:{},color:{}}},directionalLightShadows:{value:[],properties:{shadowIntensity:1,shadowBias:{},shadowNormalBias:{},shadowRadius:{},shadowMapSize:{}}},directionalShadowMap:{value:[]},directionalShadowMatrix:{value:[]},spotLights:{value:[],properties:{color:{},position:{},direction:{},distance:{},coneCos:{},penumbraCos:{},decay:{}}},spotLightShadows:{value:[],properties:{shadowIntensity:1,shadowBias:{},shadowNormalBias:{},shadowRadius:{},shadowMapSize:{}}},spotLightMap:{value:[]},spotShadowMap:{value:[]},spotLightMatrix:{value:[]},pointLights:{value:[],properties:{color:{},position:{},decay:{},distance:{}}},pointLightShadows:{value:[],properties:{shadowIntensity:1,shadowBias:{},shadowNormalBias:{},shadowRadius:{},shadowMapSize:{},shadowCameraNear:{},shadowCameraFar:{}}},pointShadowMap:{value:[]},pointShadowMatrix:{value:[]},hemisphereLights:{value:[],properties:{direction:{},skyColor:{},groundColor:{}}},rectAreaLights:{value:[],properties:{color:{},position:{},width:{},height:{}}},ltc_1:{value:null},ltc_2:{value:null}},points:{diffuse:{value:new zt(16777215)},opacity:{value:1},size:{value:1},scale:{value:1},map:{value:null},alphaMap:{value:null},alphaMapTransform:{value:new ie},alphaTest:{value:0},uvTransform:{value:new ie}},sprite:{diffuse:{value:new zt(16777215)},opacity:{value:1},center:{value:new bt(.5,.5)},rotation:{value:0},map:{value:null},mapTransform:{value:new ie},alphaMap:{value:null},alphaMapTransform:{value:new ie},alphaTest:{value:0}}},es={basic:{uniforms:Gn([It.common,It.specularmap,It.envmap,It.aomap,It.lightmap,It.fog]),vertexShader:re.meshbasic_vert,fragmentShader:re.meshbasic_frag},lambert:{uniforms:Gn([It.common,It.specularmap,It.envmap,It.aomap,It.lightmap,It.emissivemap,It.bumpmap,It.normalmap,It.displacementmap,It.fog,It.lights,{emissive:{value:new zt(0)}}]),vertexShader:re.meshlambert_vert,fragmentShader:re.meshlambert_frag},phong:{uniforms:Gn([It.common,It.specularmap,It.envmap,It.aomap,It.lightmap,It.emissivemap,It.bumpmap,It.normalmap,It.displacementmap,It.fog,It.lights,{emissive:{value:new zt(0)},specular:{value:new zt(1118481)},shininess:{value:30}}]),vertexShader:re.meshphong_vert,fragmentShader:re.meshphong_frag},standard:{uniforms:Gn([It.common,It.envmap,It.aomap,It.lightmap,It.emissivemap,It.bumpmap,It.normalmap,It.displacementmap,It.roughnessmap,It.metalnessmap,It.fog,It.lights,{emissive:{value:new zt(0)},roughness:{value:1},metalness:{value:0},envMapIntensity:{value:1}}]),vertexShader:re.meshphysical_vert,fragmentShader:re.meshphysical_frag},toon:{uniforms:Gn([It.common,It.aomap,It.lightmap,It.emissivemap,It.bumpmap,It.normalmap,It.displacementmap,It.gradientmap,It.fog,It.lights,{emissive:{value:new zt(0)}}]),vertexShader:re.meshtoon_vert,fragmentShader:re.meshtoon_frag},matcap:{uniforms:Gn([It.common,It.bumpmap,It.normalmap,It.displacementmap,It.fog,{matcap:{value:null}}]),vertexShader:re.meshmatcap_vert,fragmentShader:re.meshmatcap_frag},points:{uniforms:Gn([It.points,It.fog]),vertexShader:re.points_vert,fragmentShader:re.points_frag},dashed:{uniforms:Gn([It.common,It.fog,{scale:{value:1},dashSize:{value:1},totalSize:{value:2}}]),vertexShader:re.linedashed_vert,fragmentShader:re.linedashed_frag},depth:{uniforms:Gn([It.common,It.displacementmap]),vertexShader:re.depth_vert,fragmentShader:re.depth_frag},normal:{uniforms:Gn([It.common,It.bumpmap,It.normalmap,It.displacementmap,{opacity:{value:1}}]),vertexShader:re.meshnormal_vert,fragmentShader:re.meshnormal_frag},sprite:{uniforms:Gn([It.sprite,It.fog]),vertexShader:re.sprite_vert,fragmentShader:re.sprite_frag},background:{uniforms:{uvTransform:{value:new ie},t2D:{value:null},backgroundIntensity:{value:1}},vertexShader:re.background_vert,fragmentShader:re.background_frag},backgroundCube:{uniforms:{envMap:{value:null},flipEnvMap:{value:-1},backgroundBlurriness:{value:0},backgroundIntensity:{value:1},backgroundRotation:{value:new ie}},vertexShader:re.backgroundCube_vert,fragmentShader:re.backgroundCube_frag},cube:{uniforms:{tCube:{value:null},tFlip:{value:-1},opacity:{value:1}},vertexShader:re.cube_vert,fragmentShader:re.cube_frag},equirect:{uniforms:{tEquirect:{value:null}},vertexShader:re.equirect_vert,fragmentShader:re.equirect_frag},distanceRGBA:{uniforms:Gn([It.common,It.displacementmap,{referencePosition:{value:new D},nearDistance:{value:1},farDistance:{value:1e3}}]),vertexShader:re.distanceRGBA_vert,fragmentShader:re.distanceRGBA_frag},shadow:{uniforms:Gn([It.lights,It.fog,{color:{value:new zt(0)},opacity:{value:1}}]),vertexShader:re.shadow_vert,fragmentShader:re.shadow_frag}};es.physical={uniforms:Gn([es.standard.uniforms,{clearcoat:{value:0},clearcoatMap:{value:null},clearcoatMapTransform:{value:new ie},clearcoatNormalMap:{value:null},clearcoatNormalMapTransform:{value:new ie},clearcoatNormalScale:{value:new bt(1,1)},clearcoatRoughness:{value:0},clearcoatRoughnessMap:{value:null},clearcoatRoughnessMapTransform:{value:new ie},dispersion:{value:0},iridescence:{value:0},iridescenceMap:{value:null},iridescenceMapTransform:{value:new ie},iridescenceIOR:{value:1.3},iridescenceThicknessMinimum:{value:100},iridescenceThicknessMaximum:{value:400},iridescenceThicknessMap:{value:null},iridescenceThicknessMapTransform:{value:new ie},sheen:{value:0},sheenColor:{value:new zt(0)},sheenColorMap:{value:null},sheenColorMapTransform:{value:new ie},sheenRoughness:{value:1},sheenRoughnessMap:{value:null},sheenRoughnessMapTransform:{value:new ie},transmission:{value:0},transmissionMap:{value:null},transmissionMapTransform:{value:new ie},transmissionSamplerSize:{value:new bt},transmissionSamplerMap:{value:null},thickness:{value:0},thicknessMap:{value:null},thicknessMapTransform:{value:new ie},attenuationDistance:{value:0},attenuationColor:{value:new zt(0)},specularColor:{value:new zt(1,1,1)},specularColorMap:{value:null},specularColorMapTransform:{value:new ie},specularIntensity:{value:1},specularIntensityMap:{value:null},specularIntensityMapTransform:{value:new ie},anisotropyVector:{value:new bt},anisotropyMap:{value:null},anisotropyMapTransform:{value:new ie}}]),vertexShader:re.meshphysical_vert,fragmentShader:re.meshphysical_frag};const Oa={r:0,b:0,g:0},Qs=new en,k1=new Nt;function V1(i,t,e,n,s,o,a){const r=new zt(0);let c=o===!0?0:1,l,u,d=null,f=0,h=null;function p(x){let M=x.isScene===!0?x.background:null;return M&&M.isTexture&&(M=(x.backgroundBlurriness>0?e:t).get(M)),M}function _(x){let M=!1;const I=p(x);I===null?g(r,c):I&&I.isColor&&(g(I,1),M=!0);const P=i.xr.getEnvironmentBlendMode();P==="additive"?n.buffers.color.setClear(0,0,0,1,a):P==="alpha-blend"&&n.buffers.color.setClear(0,0,0,0,a),(i.autoClear||M)&&(n.buffers.depth.setTest(!0),n.buffers.depth.setMask(!0),n.buffers.color.setMask(!0),i.clear(i.autoClearColor,i.autoClearDepth,i.autoClearStencil))}function m(x,M){const I=p(M);I&&(I.isCubeTexture||I.mapping===306)?(u===void 0&&(u=new ve(new la(1,1,1),new Fe({name:"BackgroundCubeMaterial",uniforms:lr(es.backgroundCube.uniforms),vertexShader:es.backgroundCube.vertexShader,fragmentShader:es.backgroundCube.fragmentShader,side:1,depthTest:!1,depthWrite:!1,fog:!1})),u.geometry.deleteAttribute("normal"),u.geometry.deleteAttribute("uv"),u.onBeforeRender=function(P,U,w){this.matrixWorld.copyPosition(w.matrixWorld)},Object.defineProperty(u.material,"envMap",{get:function(){return this.uniforms.envMap.value}}),s.update(u)),Qs.copy(M.backgroundRotation),Qs.x*=-1,Qs.y*=-1,Qs.z*=-1,I.isCubeTexture&&I.isRenderTargetTexture===!1&&(Qs.y*=-1,Qs.z*=-1),u.material.uniforms.envMap.value=I,u.material.uniforms.flipEnvMap.value=I.isCubeTexture&&I.isRenderTargetTexture===!1?-1:1,u.material.uniforms.backgroundBlurriness.value=M.backgroundBlurriness,u.material.uniforms.backgroundIntensity.value=M.backgroundIntensity,u.material.uniforms.backgroundRotation.value.setFromMatrix4(k1.makeRotationFromEuler(Qs)),u.material.toneMapped=fe.getTransfer(I.colorSpace)!==Ee,(d!==I||f!==I.version||h!==i.toneMapping)&&(u.material.needsUpdate=!0,d=I,f=I.version,h=i.toneMapping),u.layers.enableAll(),x.unshift(u,u.geometry,u.material,0,0,null)):I&&I.isTexture&&(l===void 0&&(l=new ve(new Uc(2,2),new Fe({name:"BackgroundMaterial",uniforms:lr(es.background.uniforms),vertexShader:es.background.vertexShader,fragmentShader:es.background.fragmentShader,side:0,depthTest:!1,depthWrite:!1,fog:!1})),l.geometry.deleteAttribute("normal"),Object.defineProperty(l.material,"map",{get:function(){return this.uniforms.t2D.value}}),s.update(l)),l.material.uniforms.t2D.value=I,l.material.uniforms.backgroundIntensity.value=M.backgroundIntensity,l.material.toneMapped=fe.getTransfer(I.colorSpace)!==Ee,I.matrixAutoUpdate===!0&&I.updateMatrix(),l.material.uniforms.uvTransform.value.copy(I.matrix),(d!==I||f!==I.version||h!==i.toneMapping)&&(l.material.needsUpdate=!0,d=I,f=I.version,h=i.toneMapping),l.layers.enableAll(),x.unshift(l,l.geometry,l.material,0,0,null))}function g(x,M){x.getRGB(Oa,Qh(i)),n.buffers.color.setClear(Oa.r,Oa.g,Oa.b,M,a)}function S(){u!==void 0&&(u.geometry.dispose(),u.material.dispose()),l!==void 0&&(l.geometry.dispose(),l.material.dispose())}return{getClearColor:function(){return r},setClearColor:function(x,M=1){r.set(x),c=M,g(r,c)},getClearAlpha:function(){return c},setClearAlpha:function(x){c=x,g(r,c)},render:_,addToRenderList:m,dispose:S}}function W1(i,t){const e=i.getParameter(i.MAX_VERTEX_ATTRIBS),n={},s=f(null);let o=s,a=!1;function r(A,b,E,y,v){let C=!1;const G=d(y,E,b);o!==G&&(o=G,l(o.object)),C=h(A,y,E,v),C&&p(A,y,E,v),v!==null&&t.update(v,i.ELEMENT_ARRAY_BUFFER),(C||a)&&(a=!1,M(A,b,E,y),v!==null&&i.bindBuffer(i.ELEMENT_ARRAY_BUFFER,t.get(v).buffer))}function c(){return i.createVertexArray()}function l(A){return i.bindVertexArray(A)}function u(A){return i.deleteVertexArray(A)}function d(A,b,E){const y=E.wireframe===!0;let v=n[A.id];v===void 0&&(v={},n[A.id]=v);let C=v[b.id];C===void 0&&(C={},v[b.id]=C);let G=C[y];return G===void 0&&(G=f(c()),C[y]=G),G}function f(A){const b=[],E=[],y=[];for(let v=0;v<e;v++)b[v]=0,E[v]=0,y[v]=0;return{geometry:null,program:null,wireframe:!1,newAttributes:b,enabledAttributes:E,attributeDivisors:y,object:A,attributes:{},index:null}}function h(A,b,E,y){const v=o.attributes,C=b.attributes;let G=0;const N=E.getAttributes();for(const R in N)if(N[R].location>=0){const F=v[R];let Y=C[R];if(Y===void 0&&(R==="instanceMatrix"&&A.instanceMatrix&&(Y=A.instanceMatrix),R==="instanceColor"&&A.instanceColor&&(Y=A.instanceColor)),F===void 0||F.attribute!==Y||Y&&F.data!==Y.data)return!0;G++}return o.attributesNum!==G||o.index!==y}function p(A,b,E,y){const v={},C=b.attributes;let G=0;const N=E.getAttributes();for(const R in N)if(N[R].location>=0){let F=C[R];F===void 0&&(R==="instanceMatrix"&&A.instanceMatrix&&(F=A.instanceMatrix),R==="instanceColor"&&A.instanceColor&&(F=A.instanceColor));const Y={};Y.attribute=F,F&&F.data&&(Y.data=F.data),v[R]=Y,G++}o.attributes=v,o.attributesNum=G,o.index=y}function _(){const A=o.newAttributes;for(let b=0,E=A.length;b<E;b++)A[b]=0}function m(A){g(A,0)}function g(A,b){const E=o.newAttributes,y=o.enabledAttributes,v=o.attributeDivisors;E[A]=1,y[A]===0&&(i.enableVertexAttribArray(A),y[A]=1),v[A]!==b&&(i.vertexAttribDivisor(A,b),v[A]=b)}function S(){const A=o.newAttributes,b=o.enabledAttributes;for(let E=0,y=b.length;E<y;E++)b[E]!==A[E]&&(i.disableVertexAttribArray(E),b[E]=0)}function x(A,b,E,y,v,C,G){G===!0?i.vertexAttribIPointer(A,b,E,v,C):i.vertexAttribPointer(A,b,E,y,v,C)}function M(A,b,E,y){_();const v=y.attributes,C=E.getAttributes(),G=b.defaultAttributeValues;for(const N in C){const R=C[N];if(R.location>=0){let L=v[N];if(L===void 0&&(N==="instanceMatrix"&&A.instanceMatrix&&(L=A.instanceMatrix),N==="instanceColor"&&A.instanceColor&&(L=A.instanceColor)),L!==void 0){const F=L.normalized,Y=L.itemSize,H=t.get(L);if(H===void 0)continue;const k=H.buffer,z=H.type,q=H.bytesPerElement,J=z===i.INT||z===i.UNSIGNED_INT||L.gpuType===1013;if(L.isInterleavedBufferAttribute){const j=L.data,rt=j.stride,ft=L.offset;if(j.isInstancedInterleavedBuffer){for(let vt=0;vt<R.locationSize;vt++)g(R.location+vt,j.meshPerAttribute);A.isInstancedMesh!==!0&&y._maxInstanceCount===void 0&&(y._maxInstanceCount=j.meshPerAttribute*j.count)}else for(let vt=0;vt<R.locationSize;vt++)m(R.location+vt);i.bindBuffer(i.ARRAY_BUFFER,k);for(let vt=0;vt<R.locationSize;vt++)x(R.location+vt,Y/R.locationSize,z,F,rt*q,(ft+Y/R.locationSize*vt)*q,J)}else{if(L.isInstancedBufferAttribute){for(let j=0;j<R.locationSize;j++)g(R.location+j,L.meshPerAttribute);A.isInstancedMesh!==!0&&y._maxInstanceCount===void 0&&(y._maxInstanceCount=L.meshPerAttribute*L.count)}else for(let j=0;j<R.locationSize;j++)m(R.location+j);i.bindBuffer(i.ARRAY_BUFFER,k);for(let j=0;j<R.locationSize;j++)x(R.location+j,Y/R.locationSize,z,F,Y*q,Y/R.locationSize*j*q,J)}}else if(G!==void 0){const F=G[N];if(F!==void 0)switch(F.length){case 2:i.vertexAttrib2fv(R.location,F);break;case 3:i.vertexAttrib3fv(R.location,F);break;case 4:i.vertexAttrib4fv(R.location,F);break;default:i.vertexAttrib1fv(R.location,F)}}}}S()}function I(){w();for(const A in n){const b=n[A];for(const E in b){const y=b[E];for(const v in y)u(y[v].object),delete y[v];delete b[E]}delete n[A]}}function P(A){if(n[A.id]===void 0)return;const b=n[A.id];for(const E in b){const y=b[E];for(const v in y)u(y[v].object),delete y[v];delete b[E]}delete n[A.id]}function U(A){for(const b in n){const E=n[b];if(E[A.id]===void 0)continue;const y=E[A.id];for(const v in y)u(y[v].object),delete y[v];delete E[A.id]}}function w(){T(),a=!0,o!==s&&(o=s,l(o.object))}function T(){s.geometry=null,s.program=null,s.wireframe=!1}return{setup:r,reset:w,resetDefaultState:T,dispose:I,releaseStatesOfGeometry:P,releaseStatesOfProgram:U,initAttributes:_,enableAttribute:m,disableUnusedAttributes:S}}function Y1(i,t,e){let n;function s(l){n=l}function o(l,u){i.drawArrays(n,l,u),e.update(u,n,1)}function a(l,u,d){d!==0&&(i.drawArraysInstanced(n,l,u,d),e.update(u,n,d))}function r(l,u,d){if(d===0)return;t.get("WEBGL_multi_draw").multiDrawArraysWEBGL(n,l,0,u,0,d);let h=0;for(let p=0;p<d;p++)h+=u[p];e.update(h,n,1)}function c(l,u,d,f){if(d===0)return;const h=t.get("WEBGL_multi_draw");if(h===null)for(let p=0;p<l.length;p++)a(l[p],u[p],f[p]);else{h.multiDrawArraysInstancedWEBGL(n,l,0,u,0,f,0,d);let p=0;for(let _=0;_<d;_++)p+=u[_]*f[_];e.update(p,n,1)}}this.setMode=s,this.render=o,this.renderInstances=a,this.renderMultiDraw=r,this.renderMultiDrawInstances=c}function K1(i,t,e,n){let s;function o(){if(s!==void 0)return s;if(t.has("EXT_texture_filter_anisotropic")===!0){const U=t.get("EXT_texture_filter_anisotropic");s=i.getParameter(U.MAX_TEXTURE_MAX_ANISOTROPY_EXT)}else s=0;return s}function a(U){return!(U!==1023&&n.convert(U)!==i.getParameter(i.IMPLEMENTATION_COLOR_READ_FORMAT))}function r(U){const w=U===1016&&(t.has("EXT_color_buffer_half_float")||t.has("EXT_color_buffer_float"));return!(U!==1009&&n.convert(U)!==i.getParameter(i.IMPLEMENTATION_COLOR_READ_TYPE)&&U!==1015&&!w)}function c(U){if(U==="highp"){if(i.getShaderPrecisionFormat(i.VERTEX_SHADER,i.HIGH_FLOAT).precision>0&&i.getShaderPrecisionFormat(i.FRAGMENT_SHADER,i.HIGH_FLOAT).precision>0)return"highp";U="mediump"}return U==="mediump"&&i.getShaderPrecisionFormat(i.VERTEX_SHADER,i.MEDIUM_FLOAT).precision>0&&i.getShaderPrecisionFormat(i.FRAGMENT_SHADER,i.MEDIUM_FLOAT).precision>0?"mediump":"lowp"}let l=e.precision!==void 0?e.precision:"highp";const u=c(l);u!==l&&(console.warn("THREE.WebGLRenderer:",l,"not supported, using",u,"instead."),l=u);const d=e.logarithmicDepthBuffer===!0,f=e.reverseDepthBuffer===!0&&t.has("EXT_clip_control"),h=i.getParameter(i.MAX_TEXTURE_IMAGE_UNITS),p=i.getParameter(i.MAX_VERTEX_TEXTURE_IMAGE_UNITS),_=i.getParameter(i.MAX_TEXTURE_SIZE),m=i.getParameter(i.MAX_CUBE_MAP_TEXTURE_SIZE),g=i.getParameter(i.MAX_VERTEX_ATTRIBS),S=i.getParameter(i.MAX_VERTEX_UNIFORM_VECTORS),x=i.getParameter(i.MAX_VARYING_VECTORS),M=i.getParameter(i.MAX_FRAGMENT_UNIFORM_VECTORS),I=p>0,P=i.getParameter(i.MAX_SAMPLES);return{isWebGL2:!0,getMaxAnisotropy:o,getMaxPrecision:c,textureFormatReadable:a,textureTypeReadable:r,precision:l,logarithmicDepthBuffer:d,reverseDepthBuffer:f,maxTextures:h,maxVertexTextures:p,maxTextureSize:_,maxCubemapSize:m,maxAttributes:g,maxVertexUniforms:S,maxVaryings:x,maxFragmentUniforms:M,vertexTextures:I,maxSamples:P}}function X1(i){const t=this;let e=null,n=0,s=!1,o=!1;const a=new eo,r=new ie,c={value:null,needsUpdate:!1};this.uniform=c,this.numPlanes=0,this.numIntersection=0,this.init=function(d,f){const h=d.length!==0||f||n!==0||s;return s=f,n=d.length,h},this.beginShadows=function(){o=!0,u(null)},this.endShadows=function(){o=!1},this.setGlobalState=function(d,f){e=u(d,f,0)},this.setState=function(d,f,h){const p=d.clippingPlanes,_=d.clipIntersection,m=d.clipShadows,g=i.get(d);if(!s||p===null||p.length===0||o&&!m)o?u(null):l();else{const S=o?0:n,x=S*4;let M=g.clippingState||null;c.value=M,M=u(p,f,x,h);for(let I=0;I!==x;++I)M[I]=e[I];g.clippingState=M,this.numIntersection=_?this.numPlanes:0,this.numPlanes+=S}};function l(){c.value!==e&&(c.value=e,c.needsUpdate=n>0),t.numPlanes=n,t.numIntersection=0}function u(d,f,h,p){const _=d!==null?d.length:0;let m=null;if(_!==0){if(m=c.value,p!==!0||m===null){const g=h+_*4,S=f.matrixWorldInverse;r.getNormalMatrix(S),(m===null||m.length<g)&&(m=new Float32Array(g));for(let x=0,M=h;x!==_;++x,M+=4)a.copy(d[x]).applyMatrix4(S,r),a.normal.toArray(m,M),m[M+3]=a.constant}c.value=m,c.needsUpdate=!0}return t.numPlanes=_,t.numIntersection=0,m}}function q1(i){let t=new WeakMap;function e(a,r){return r===303?a.mapping=301:r===304&&(a.mapping=302),a}function n(a){if(a&&a.isTexture){const r=a.mapping;if(r===303||r===304)if(t.has(a)){const c=t.get(a).texture;return e(c,a.mapping)}else{const c=a.image;if(c&&c.height>0){const l=new b0(c.height);return l.fromEquirectangularTexture(i,a),t.set(a,l),a.addEventListener("dispose",s),e(l.texture,a.mapping)}else return null}}return a}function s(a){const r=a.target;r.removeEventListener("dispose",s);const c=t.get(r);c!==void 0&&(t.delete(r),c.dispose())}function o(){t=new WeakMap}return{get:n,dispose:o}}const jo=4,Ed=[.125,.215,.35,.446,.526,.582],oo=20,gl=new Au,Ad=new zt;let _l=null,vl=0,xl=0,Ml=!1;const no=(1+Math.sqrt(5))/2,Bo=1/no,Rd=[new D(-no,Bo,0),new D(no,Bo,0),new D(-Bo,0,no),new D(Bo,0,no),new D(0,no,-Bo),new D(0,no,Bo),new D(-1,1,-1),new D(1,1,-1),new D(-1,1,1),new D(1,1,1)];class bd{constructor(t){this._renderer=t,this._pingPongRenderTarget=null,this._lodMax=0,this._cubeSize=0,this._lodPlanes=[],this._sizeLods=[],this._sigmas=[],this._blurMaterial=null,this._cubemapMaterial=null,this._equirectMaterial=null,this._compileMaterial(this._blurMaterial)}fromScene(t,e=0,n=.1,s=100){_l=this._renderer.getRenderTarget(),vl=this._renderer.getActiveCubeFace(),xl=this._renderer.getActiveMipmapLevel(),Ml=this._renderer.xr.enabled,this._renderer.xr.enabled=!1,this._setSize(256);const o=this._allocateTargets();return o.depthBuffer=!0,this._sceneToCubeUV(t,n,s,o),e>0&&this._blur(o,0,0,e),this._applyPMREM(o),this._cleanup(o),o}fromEquirectangular(t,e=null){return this._fromTexture(t,e)}fromCubemap(t,e=null){return this._fromTexture(t,e)}compileCubemapShader(){this._cubemapMaterial===null&&(this._cubemapMaterial=Ld(),this._compileMaterial(this._cubemapMaterial))}compileEquirectangularShader(){this._equirectMaterial===null&&(this._equirectMaterial=wd(),this._compileMaterial(this._equirectMaterial))}dispose(){this._dispose(),this._cubemapMaterial!==null&&this._cubemapMaterial.dispose(),this._equirectMaterial!==null&&this._equirectMaterial.dispose()}_setSize(t){this._lodMax=Math.floor(Math.log2(t)),this._cubeSize=Math.pow(2,this._lodMax)}_dispose(){this._blurMaterial!==null&&this._blurMaterial.dispose(),this._pingPongRenderTarget!==null&&this._pingPongRenderTarget.dispose();for(let t=0;t<this._lodPlanes.length;t++)this._lodPlanes[t].dispose()}_cleanup(t){this._renderer.setRenderTarget(_l,vl,xl),this._renderer.xr.enabled=Ml,t.scissorTest=!1,za(t,0,0,t.width,t.height)}_fromTexture(t,e){t.mapping===301||t.mapping===302?this._setSize(t.image.length===0?16:t.image[0].width||t.image[0].image.width):this._setSize(t.image.width/4),_l=this._renderer.getRenderTarget(),vl=this._renderer.getActiveCubeFace(),xl=this._renderer.getActiveMipmapLevel(),Ml=this._renderer.xr.enabled,this._renderer.xr.enabled=!1;const n=e||this._allocateTargets();return this._textureToCubeUV(t,n),this._applyPMREM(n),this._cleanup(n),n}_allocateTargets(){const t=3*Math.max(this._cubeSize,112),e=4*this._cubeSize,n={magFilter:1006,minFilter:1006,generateMipmaps:!1,type:1016,format:1023,colorSpace:ar,depthBuffer:!1},s=Cd(t,e,n);if(this._pingPongRenderTarget===null||this._pingPongRenderTarget.width!==t||this._pingPongRenderTarget.height!==e){this._pingPongRenderTarget!==null&&this._dispose(),this._pingPongRenderTarget=Cd(t,e,n);const{_lodMax:o}=this;({sizeLods:this._sizeLods,lodPlanes:this._lodPlanes,sigmas:this._sigmas}=$1(o)),this._blurMaterial=Z1(o,t,e)}return s}_compileMaterial(t){const e=new ve(this._lodPlanes[0],t);this._renderer.compile(e,gl)}_sceneToCubeUV(t,e,n,s){const r=new ci(90,1,e,n),c=[1,-1,1,1,1,1],l=[1,1,1,-1,-1,-1],u=this._renderer,d=u.autoClear,f=u.toneMapping;u.getClearColor(Ad),u.toneMapping=0,u.autoClear=!1;const h=new gu({name:"PMREM.Background",side:1,depthWrite:!1,depthTest:!1}),p=new ve(new la,h);let _=!1;const m=t.background;m?m.isColor&&(h.color.copy(m),t.background=null,_=!0):(h.color.copy(Ad),_=!0);for(let g=0;g<6;g++){const S=g%3;S===0?(r.up.set(0,c[g],0),r.lookAt(l[g],0,0)):S===1?(r.up.set(0,0,c[g]),r.lookAt(0,l[g],0)):(r.up.set(0,c[g],0),r.lookAt(0,0,l[g]));const x=this._cubeSize;za(s,S*x,g>2?x:0,x,x),u.setRenderTarget(s),_&&u.render(p,r),u.render(t,r)}p.geometry.dispose(),p.material.dispose(),u.toneMapping=f,u.autoClear=d,t.background=m}_textureToCubeUV(t,e){const n=this._renderer,s=t.mapping===301||t.mapping===302;s?(this._cubemapMaterial===null&&(this._cubemapMaterial=Ld()),this._cubemapMaterial.uniforms.flipEnvMap.value=t.isRenderTargetTexture===!1?-1:1):this._equirectMaterial===null&&(this._equirectMaterial=wd());const o=s?this._cubemapMaterial:this._equirectMaterial,a=new ve(this._lodPlanes[0],o),r=o.uniforms;r.envMap.value=t;const c=this._cubeSize;za(e,0,0,3*c,2*c),n.setRenderTarget(e),n.render(a,gl)}_applyPMREM(t){const e=this._renderer,n=e.autoClear;e.autoClear=!1;const s=this._lodPlanes.length;for(let o=1;o<s;o++){const a=Math.sqrt(this._sigmas[o]*this._sigmas[o]-this._sigmas[o-1]*this._sigmas[o-1]),r=Rd[(s-o-1)%Rd.length];this._blur(t,o-1,o,a,r)}e.autoClear=n}_blur(t,e,n,s,o){const a=this._pingPongRenderTarget;this._halfBlur(t,a,e,n,s,"latitudinal",o),this._halfBlur(a,t,n,n,s,"longitudinal",o)}_halfBlur(t,e,n,s,o,a,r){const c=this._renderer,l=this._blurMaterial;a!=="latitudinal"&&a!=="longitudinal"&&console.error("blur direction must be either latitudinal or longitudinal!");const u=3,d=new ve(this._lodPlanes[s],l),f=l.uniforms,h=this._sizeLods[n]-1,p=isFinite(o)?Math.PI/(2*h):2*Math.PI/(2*oo-1),_=o/p,m=isFinite(o)?1+Math.floor(u*_):oo;m>oo&&console.warn(`sigmaRadians, ${o}, is too large and will clip, as it requested ${m} samples when the maximum is set to ${oo}`);const g=[];let S=0;for(let U=0;U<oo;++U){const w=U/_,T=Math.exp(-w*w/2);g.push(T),U===0?S+=T:U<m&&(S+=2*T)}for(let U=0;U<g.length;U++)g[U]=g[U]/S;f.envMap.value=t.texture,f.samples.value=m,f.weights.value=g,f.latitudinal.value=a==="latitudinal",r&&(f.poleAxis.value=r);const{_lodMax:x}=this;f.dTheta.value=p,f.mipInt.value=x-n;const M=this._sizeLods[s],I=3*M*(s>x-jo?s-x+jo:0),P=4*(this._cubeSize-M);za(e,I,P,3*M,2*M),c.setRenderTarget(e),c.render(d,gl)}}function $1(i){const t=[],e=[],n=[];let s=i;const o=i-jo+1+Ed.length;for(let a=0;a<o;a++){const r=Math.pow(2,s);e.push(r);let c=1/r;a>i-jo?c=Ed[a-i+jo-1]:a===0&&(c=0),n.push(c);const l=1/(r-2),u=-l,d=1+l,f=[u,u,d,u,d,d,u,u,d,d,u,d],h=6,p=6,_=3,m=2,g=1,S=new Float32Array(_*p*h),x=new Float32Array(m*p*h),M=new Float32Array(g*p*h);for(let P=0;P<h;P++){const U=P%3*2/3-1,w=P>2?0:-1,T=[U,w,0,U+2/3,w,0,U+2/3,w+1,0,U,w,0,U+2/3,w+1,0,U,w+1,0];S.set(T,_*p*P),x.set(f,m*p*P);const A=[P,P,P,P,P,P];M.set(A,g*p*P)}const I=new dn;I.setAttribute("position",new bi(S,_)),I.setAttribute("uv",new bi(x,m)),I.setAttribute("faceIndex",new bi(M,g)),t.push(I),s>jo&&s--}return{lodPlanes:t,sizeLods:e,sigmas:n}}function Cd(i,t,e){const n=new li(i,t,e);return n.texture.mapping=306,n.texture.name="PMREM.cubeUv",n.scissorTest=!0,n}function za(i,t,e,n,s){i.viewport.set(t,e,n,s),i.scissor.set(t,e,n,s)}function Z1(i,t,e){const n=new Float32Array(oo),s=new D(0,1,0);return new Fe({name:"SphericalGaussianBlur",defines:{n:oo,CUBEUV_TEXEL_WIDTH:1/t,CUBEUV_TEXEL_HEIGHT:1/e,CUBEUV_MAX_MIP:`${i}.0`},uniforms:{envMap:{value:null},samples:{value:1},weights:{value:n},latitudinal:{value:!1},dTheta:{value:0},mipInt:{value:0},poleAxis:{value:s}},vertexShader:Ru(),fragmentShader:`

			precision mediump float;
			precision mediump int;

			varying vec3 vOutputDirection;

			uniform sampler2D envMap;
			uniform int samples;
			uniform float weights[ n ];
			uniform bool latitudinal;
			uniform float dTheta;
			uniform float mipInt;
			uniform vec3 poleAxis;

			#define ENVMAP_TYPE_CUBE_UV
			#include <cube_uv_reflection_fragment>

			vec3 getSample( float theta, vec3 axis ) {

				float cosTheta = cos( theta );
				// Rodrigues' axis-angle rotation
				vec3 sampleDirection = vOutputDirection * cosTheta
					+ cross( axis, vOutputDirection ) * sin( theta )
					+ axis * dot( axis, vOutputDirection ) * ( 1.0 - cosTheta );

				return bilinearCubeUV( envMap, sampleDirection, mipInt );

			}

			void main() {

				vec3 axis = latitudinal ? poleAxis : cross( poleAxis, vOutputDirection );

				if ( all( equal( axis, vec3( 0.0 ) ) ) ) {

					axis = vec3( vOutputDirection.z, 0.0, - vOutputDirection.x );

				}

				axis = normalize( axis );

				gl_FragColor = vec4( 0.0, 0.0, 0.0, 1.0 );
				gl_FragColor.rgb += weights[ 0 ] * getSample( 0.0, axis );

				for ( int i = 1; i < n; i++ ) {

					if ( i >= samples ) {

						break;

					}

					float theta = dTheta * float( i );
					gl_FragColor.rgb += weights[ i ] * getSample( -1.0 * theta, axis );
					gl_FragColor.rgb += weights[ i ] * getSample( theta, axis );

				}

			}
		`,blending:0,depthTest:!1,depthWrite:!1})}function wd(){return new Fe({name:"EquirectangularToCubeUV",uniforms:{envMap:{value:null}},vertexShader:Ru(),fragmentShader:`

			precision mediump float;
			precision mediump int;

			varying vec3 vOutputDirection;

			uniform sampler2D envMap;

			#include <common>

			void main() {

				vec3 outputDirection = normalize( vOutputDirection );
				vec2 uv = equirectUv( outputDirection );

				gl_FragColor = vec4( texture2D ( envMap, uv ).rgb, 1.0 );

			}
		`,blending:0,depthTest:!1,depthWrite:!1})}function Ld(){return new Fe({name:"CubemapToCubeUV",uniforms:{envMap:{value:null},flipEnvMap:{value:-1}},vertexShader:Ru(),fragmentShader:`

			precision mediump float;
			precision mediump int;

			uniform float flipEnvMap;

			varying vec3 vOutputDirection;

			uniform samplerCube envMap;

			void main() {

				gl_FragColor = textureCube( envMap, vec3( flipEnvMap * vOutputDirection.x, vOutputDirection.yz ) );

			}
		`,blending:0,depthTest:!1,depthWrite:!1})}function Ru(){return`

		precision mediump float;
		precision mediump int;

		attribute float faceIndex;

		varying vec3 vOutputDirection;

		// RH coordinate system; PMREM face-indexing convention
		vec3 getDirection( vec2 uv, float face ) {

			uv = 2.0 * uv - 1.0;

			vec3 direction = vec3( uv, 1.0 );

			if ( face == 0.0 ) {

				direction = direction.zyx; // ( 1, v, u ) pos x

			} else if ( face == 1.0 ) {

				direction = direction.xzy;
				direction.xz *= -1.0; // ( -u, 1, -v ) pos y

			} else if ( face == 2.0 ) {

				direction.x *= -1.0; // ( -u, v, 1 ) pos z

			} else if ( face == 3.0 ) {

				direction = direction.zyx;
				direction.xz *= -1.0; // ( -1, v, -u ) neg x

			} else if ( face == 4.0 ) {

				direction = direction.xzy;
				direction.xy *= -1.0; // ( -u, -1, v ) neg y

			} else if ( face == 5.0 ) {

				direction.z *= -1.0; // ( u, v, -1 ) neg z

			}

			return direction;

		}

		void main() {

			vOutputDirection = getDirection( uv, faceIndex );
			gl_Position = vec4( position, 1.0 );

		}
	`}function Q1(i){let t=new WeakMap,e=null;function n(r){if(r&&r.isTexture){const c=r.mapping,l=c===303||c===304,u=c===301||c===302;if(l||u){let d=t.get(r);const f=d!==void 0?d.texture.pmremVersion:0;if(r.isRenderTargetTexture&&r.pmremVersion!==f)return e===null&&(e=new bd(i)),d=l?e.fromEquirectangular(r,d):e.fromCubemap(r,d),d.texture.pmremVersion=r.pmremVersion,t.set(r,d),d.texture;if(d!==void 0)return d.texture;{const h=r.image;return l&&h&&h.height>0||u&&h&&s(h)?(e===null&&(e=new bd(i)),d=l?e.fromEquirectangular(r):e.fromCubemap(r),d.texture.pmremVersion=r.pmremVersion,t.set(r,d),r.addEventListener("dispose",o),d.texture):null}}}return r}function s(r){let c=0;const l=6;for(let u=0;u<l;u++)r[u]!==void 0&&c++;return c===l}function o(r){const c=r.target;c.removeEventListener("dispose",o);const l=t.get(c);l!==void 0&&(t.delete(c),l.dispose())}function a(){t=new WeakMap,e!==null&&(e.dispose(),e=null)}return{get:n,dispose:a}}function j1(i){const t={};function e(n){if(t[n]!==void 0)return t[n];let s;switch(n){case"WEBGL_depth_texture":s=i.getExtension("WEBGL_depth_texture")||i.getExtension("MOZ_WEBGL_depth_texture")||i.getExtension("WEBKIT_WEBGL_depth_texture");break;case"EXT_texture_filter_anisotropic":s=i.getExtension("EXT_texture_filter_anisotropic")||i.getExtension("MOZ_EXT_texture_filter_anisotropic")||i.getExtension("WEBKIT_EXT_texture_filter_anisotropic");break;case"WEBGL_compressed_texture_s3tc":s=i.getExtension("WEBGL_compressed_texture_s3tc")||i.getExtension("MOZ_WEBGL_compressed_texture_s3tc")||i.getExtension("WEBKIT_WEBGL_compressed_texture_s3tc");break;case"WEBGL_compressed_texture_pvrtc":s=i.getExtension("WEBGL_compressed_texture_pvrtc")||i.getExtension("WEBKIT_WEBGL_compressed_texture_pvrtc");break;default:s=i.getExtension(n)}return t[n]=s,s}return{has:function(n){return e(n)!==null},init:function(){e("EXT_color_buffer_float"),e("WEBGL_clip_cull_distance"),e("OES_texture_float_linear"),e("EXT_color_buffer_half_float"),e("WEBGL_multisampled_render_to_texture"),e("WEBGL_render_shared_exponent")},get:function(n){const s=e(n);return s===null&&qo("THREE.WebGLRenderer: "+n+" extension not supported."),s}}}function J1(i,t,e,n){const s={},o=new WeakMap;function a(d){const f=d.target;f.index!==null&&t.remove(f.index);for(const p in f.attributes)t.remove(f.attributes[p]);f.removeEventListener("dispose",a),delete s[f.id];const h=o.get(f);h&&(t.remove(h),o.delete(f)),n.releaseStatesOfGeometry(f),f.isInstancedBufferGeometry===!0&&delete f._maxInstanceCount,e.memory.geometries--}function r(d,f){return s[f.id]===!0||(f.addEventListener("dispose",a),s[f.id]=!0,e.memory.geometries++),f}function c(d){const f=d.attributes;for(const h in f)t.update(f[h],i.ARRAY_BUFFER)}function l(d){const f=[],h=d.index,p=d.attributes.position;let _=0;if(h!==null){const S=h.array;_=h.version;for(let x=0,M=S.length;x<M;x+=3){const I=S[x+0],P=S[x+1],U=S[x+2];f.push(I,P,P,U,U,I)}}else if(p!==void 0){const S=p.array;_=p.version;for(let x=0,M=S.length/3-1;x<M;x+=3){const I=x+0,P=x+1,U=x+2;f.push(I,P,P,U,U,I)}}else return;const m=new(Yh(f)?Zh:$h)(f,1);m.version=_;const g=o.get(d);g&&t.remove(g),o.set(d,m)}function u(d){const f=o.get(d);if(f){const h=d.index;h!==null&&f.version<h.version&&l(d)}else l(d);return o.get(d)}return{get:r,update:c,getWireframeAttribute:u}}function tg(i,t,e){let n;function s(f){n=f}let o,a;function r(f){o=f.type,a=f.bytesPerElement}function c(f,h){i.drawElements(n,h,o,f*a),e.update(h,n,1)}function l(f,h,p){p!==0&&(i.drawElementsInstanced(n,h,o,f*a,p),e.update(h,n,p))}function u(f,h,p){if(p===0)return;t.get("WEBGL_multi_draw").multiDrawElementsWEBGL(n,h,0,o,f,0,p);let m=0;for(let g=0;g<p;g++)m+=h[g];e.update(m,n,1)}function d(f,h,p,_){if(p===0)return;const m=t.get("WEBGL_multi_draw");if(m===null)for(let g=0;g<f.length;g++)l(f[g]/a,h[g],_[g]);else{m.multiDrawElementsInstancedWEBGL(n,h,0,o,f,0,_,0,p);let g=0;for(let S=0;S<p;S++)g+=h[S]*_[S];e.update(g,n,1)}}this.setMode=s,this.setIndex=r,this.render=c,this.renderInstances=l,this.renderMultiDraw=u,this.renderMultiDrawInstances=d}function eg(i){const t={geometries:0,textures:0},e={frame:0,calls:0,triangles:0,points:0,lines:0};function n(o,a,r){switch(e.calls++,a){case i.TRIANGLES:e.triangles+=r*(o/3);break;case i.LINES:e.lines+=r*(o/2);break;case i.LINE_STRIP:e.lines+=r*(o-1);break;case i.LINE_LOOP:e.lines+=r*o;break;case i.POINTS:e.points+=r*o;break;default:console.error("THREE.WebGLInfo: Unknown draw mode:",a);break}}function s(){e.calls=0,e.triangles=0,e.points=0,e.lines=0}return{memory:t,render:e,programs:null,autoReset:!0,reset:s,update:n}}function ng(i,t,e){const n=new WeakMap,s=new be;function o(a,r,c){const l=a.morphTargetInfluences,u=r.morphAttributes.position||r.morphAttributes.normal||r.morphAttributes.color,d=u!==void 0?u.length:0;let f=n.get(r);if(f===void 0||f.count!==d){let T=function(){U.dispose(),n.delete(r),r.removeEventListener("dispose",T)};f!==void 0&&f.texture.dispose();const h=r.morphAttributes.position!==void 0,p=r.morphAttributes.normal!==void 0,_=r.morphAttributes.color!==void 0,m=r.morphAttributes.position||[],g=r.morphAttributes.normal||[],S=r.morphAttributes.color||[];let x=0;h===!0&&(x=1),p===!0&&(x=2),_===!0&&(x=3);let M=r.attributes.position.count*x,I=1;M>t.maxTextureSize&&(I=Math.ceil(M/t.maxTextureSize),M=t.maxTextureSize);const P=new Float32Array(M*I*4*d),U=new Xh(P,M,I,d);U.type=1015,U.needsUpdate=!0;const w=x*4;for(let A=0;A<d;A++){const b=m[A],E=g[A],y=S[A],v=M*I*4*A;for(let C=0;C<b.count;C++){const G=C*w;h===!0&&(s.fromBufferAttribute(b,C),P[v+G+0]=s.x,P[v+G+1]=s.y,P[v+G+2]=s.z,P[v+G+3]=0),p===!0&&(s.fromBufferAttribute(E,C),P[v+G+4]=s.x,P[v+G+5]=s.y,P[v+G+6]=s.z,P[v+G+7]=0),_===!0&&(s.fromBufferAttribute(y,C),P[v+G+8]=s.x,P[v+G+9]=s.y,P[v+G+10]=s.z,P[v+G+11]=y.itemSize===4?s.w:1)}}f={count:d,texture:U,size:new bt(M,I)},n.set(r,f),r.addEventListener("dispose",T)}if(a.isInstancedMesh===!0&&a.morphTexture!==null)c.getUniforms().setValue(i,"morphTexture",a.morphTexture,e);else{let h=0;for(let _=0;_<l.length;_++)h+=l[_];const p=r.morphTargetsRelative?1:1-h;c.getUniforms().setValue(i,"morphTargetBaseInfluence",p),c.getUniforms().setValue(i,"morphTargetInfluences",l)}c.getUniforms().setValue(i,"morphTargetsTexture",f.texture,e),c.getUniforms().setValue(i,"morphTargetsTextureSize",f.size)}return{update:o}}function ig(i,t,e,n){let s=new WeakMap;function o(c){const l=n.render.frame,u=c.geometry,d=t.get(c,u);if(s.get(d)!==l&&(t.update(d),s.set(d,l)),c.isInstancedMesh&&(c.hasEventListener("dispose",r)===!1&&c.addEventListener("dispose",r),s.get(c)!==l&&(e.update(c.instanceMatrix,i.ARRAY_BUFFER),c.instanceColor!==null&&e.update(c.instanceColor,i.ARRAY_BUFFER),s.set(c,l))),c.isSkinnedMesh){const f=c.skeleton;s.get(f)!==l&&(f.update(),s.set(f,l))}return d}function a(){s=new WeakMap}function r(c){const l=c.target;l.removeEventListener("dispose",r),e.remove(l.instanceMatrix),l.instanceColor!==null&&e.remove(l.instanceColor)}return{update:o,dispose:a}}const hf=new In,Pd=new xu(1,1),ff=new Xh,pf=new h0,mf=new Jh,Id=[],Dd=[],Ud=new Float32Array(16),Bd=new Float32Array(9),Nd=new Float32Array(4);function gr(i,t,e){const n=i[0];if(n<=0||n>0)return i;const s=t*e;let o=Id[s];if(o===void 0&&(o=new Float32Array(s),Id[s]=o),t!==0){n.toArray(o,0);for(let a=1,r=0;a!==t;++a)r+=e,i[a].toArray(o,r)}return o}function ln(i,t){if(i.length!==t.length)return!1;for(let e=0,n=i.length;e<n;e++)if(i[e]!==t[e])return!1;return!0}function un(i,t){for(let e=0,n=t.length;e<n;e++)i[e]=t[e]}function Nc(i,t){let e=Dd[t];e===void 0&&(e=new Int32Array(t),Dd[t]=e);for(let n=0;n!==t;++n)e[n]=i.allocateTextureUnit();return e}function sg(i,t){const e=this.cache;e[0]!==t&&(i.uniform1f(this.addr,t),e[0]=t)}function og(i,t){const e=this.cache;if(t.x!==void 0)(e[0]!==t.x||e[1]!==t.y)&&(i.uniform2f(this.addr,t.x,t.y),e[0]=t.x,e[1]=t.y);else{if(ln(e,t))return;i.uniform2fv(this.addr,t),un(e,t)}}function rg(i,t){const e=this.cache;if(t.x!==void 0)(e[0]!==t.x||e[1]!==t.y||e[2]!==t.z)&&(i.uniform3f(this.addr,t.x,t.y,t.z),e[0]=t.x,e[1]=t.y,e[2]=t.z);else if(t.r!==void 0)(e[0]!==t.r||e[1]!==t.g||e[2]!==t.b)&&(i.uniform3f(this.addr,t.r,t.g,t.b),e[0]=t.r,e[1]=t.g,e[2]=t.b);else{if(ln(e,t))return;i.uniform3fv(this.addr,t),un(e,t)}}function ag(i,t){const e=this.cache;if(t.x!==void 0)(e[0]!==t.x||e[1]!==t.y||e[2]!==t.z||e[3]!==t.w)&&(i.uniform4f(this.addr,t.x,t.y,t.z,t.w),e[0]=t.x,e[1]=t.y,e[2]=t.z,e[3]=t.w);else{if(ln(e,t))return;i.uniform4fv(this.addr,t),un(e,t)}}function cg(i,t){const e=this.cache,n=t.elements;if(n===void 0){if(ln(e,t))return;i.uniformMatrix2fv(this.addr,!1,t),un(e,t)}else{if(ln(e,n))return;Nd.set(n),i.uniformMatrix2fv(this.addr,!1,Nd),un(e,n)}}function lg(i,t){const e=this.cache,n=t.elements;if(n===void 0){if(ln(e,t))return;i.uniformMatrix3fv(this.addr,!1,t),un(e,t)}else{if(ln(e,n))return;Bd.set(n),i.uniformMatrix3fv(this.addr,!1,Bd),un(e,n)}}function ug(i,t){const e=this.cache,n=t.elements;if(n===void 0){if(ln(e,t))return;i.uniformMatrix4fv(this.addr,!1,t),un(e,t)}else{if(ln(e,n))return;Ud.set(n),i.uniformMatrix4fv(this.addr,!1,Ud),un(e,n)}}function dg(i,t){const e=this.cache;e[0]!==t&&(i.uniform1i(this.addr,t),e[0]=t)}function hg(i,t){const e=this.cache;if(t.x!==void 0)(e[0]!==t.x||e[1]!==t.y)&&(i.uniform2i(this.addr,t.x,t.y),e[0]=t.x,e[1]=t.y);else{if(ln(e,t))return;i.uniform2iv(this.addr,t),un(e,t)}}function fg(i,t){const e=this.cache;if(t.x!==void 0)(e[0]!==t.x||e[1]!==t.y||e[2]!==t.z)&&(i.uniform3i(this.addr,t.x,t.y,t.z),e[0]=t.x,e[1]=t.y,e[2]=t.z);else{if(ln(e,t))return;i.uniform3iv(this.addr,t),un(e,t)}}function pg(i,t){const e=this.cache;if(t.x!==void 0)(e[0]!==t.x||e[1]!==t.y||e[2]!==t.z||e[3]!==t.w)&&(i.uniform4i(this.addr,t.x,t.y,t.z,t.w),e[0]=t.x,e[1]=t.y,e[2]=t.z,e[3]=t.w);else{if(ln(e,t))return;i.uniform4iv(this.addr,t),un(e,t)}}function mg(i,t){const e=this.cache;e[0]!==t&&(i.uniform1ui(this.addr,t),e[0]=t)}function gg(i,t){const e=this.cache;if(t.x!==void 0)(e[0]!==t.x||e[1]!==t.y)&&(i.uniform2ui(this.addr,t.x,t.y),e[0]=t.x,e[1]=t.y);else{if(ln(e,t))return;i.uniform2uiv(this.addr,t),un(e,t)}}function _g(i,t){const e=this.cache;if(t.x!==void 0)(e[0]!==t.x||e[1]!==t.y||e[2]!==t.z)&&(i.uniform3ui(this.addr,t.x,t.y,t.z),e[0]=t.x,e[1]=t.y,e[2]=t.z);else{if(ln(e,t))return;i.uniform3uiv(this.addr,t),un(e,t)}}function vg(i,t){const e=this.cache;if(t.x!==void 0)(e[0]!==t.x||e[1]!==t.y||e[2]!==t.z||e[3]!==t.w)&&(i.uniform4ui(this.addr,t.x,t.y,t.z,t.w),e[0]=t.x,e[1]=t.y,e[2]=t.z,e[3]=t.w);else{if(ln(e,t))return;i.uniform4uiv(this.addr,t),un(e,t)}}function xg(i,t,e){const n=this.cache,s=e.allocateTextureUnit();n[0]!==s&&(i.uniform1i(this.addr,s),n[0]=s);let o;this.type===i.SAMPLER_2D_SHADOW?(Pd.compareFunction=515,o=Pd):o=hf,e.setTexture2D(t||o,s)}function Mg(i,t,e){const n=this.cache,s=e.allocateTextureUnit();n[0]!==s&&(i.uniform1i(this.addr,s),n[0]=s),e.setTexture3D(t||pf,s)}function Sg(i,t,e){const n=this.cache,s=e.allocateTextureUnit();n[0]!==s&&(i.uniform1i(this.addr,s),n[0]=s),e.setTextureCube(t||mf,s)}function yg(i,t,e){const n=this.cache,s=e.allocateTextureUnit();n[0]!==s&&(i.uniform1i(this.addr,s),n[0]=s),e.setTexture2DArray(t||ff,s)}function Tg(i){switch(i){case 5126:return sg;case 35664:return og;case 35665:return rg;case 35666:return ag;case 35674:return cg;case 35675:return lg;case 35676:return ug;case 5124:case 35670:return dg;case 35667:case 35671:return hg;case 35668:case 35672:return fg;case 35669:case 35673:return pg;case 5125:return mg;case 36294:return gg;case 36295:return _g;case 36296:return vg;case 35678:case 36198:case 36298:case 36306:case 35682:return xg;case 35679:case 36299:case 36307:return Mg;case 35680:case 36300:case 36308:case 36293:return Sg;case 36289:case 36303:case 36311:case 36292:return yg}}function Eg(i,t){i.uniform1fv(this.addr,t)}function Ag(i,t){const e=gr(t,this.size,2);i.uniform2fv(this.addr,e)}function Rg(i,t){const e=gr(t,this.size,3);i.uniform3fv(this.addr,e)}function bg(i,t){const e=gr(t,this.size,4);i.uniform4fv(this.addr,e)}function Cg(i,t){const e=gr(t,this.size,4);i.uniformMatrix2fv(this.addr,!1,e)}function wg(i,t){const e=gr(t,this.size,9);i.uniformMatrix3fv(this.addr,!1,e)}function Lg(i,t){const e=gr(t,this.size,16);i.uniformMatrix4fv(this.addr,!1,e)}function Pg(i,t){i.uniform1iv(this.addr,t)}function Ig(i,t){i.uniform2iv(this.addr,t)}function Dg(i,t){i.uniform3iv(this.addr,t)}function Ug(i,t){i.uniform4iv(this.addr,t)}function Bg(i,t){i.uniform1uiv(this.addr,t)}function Ng(i,t){i.uniform2uiv(this.addr,t)}function Fg(i,t){i.uniform3uiv(this.addr,t)}function Gg(i,t){i.uniform4uiv(this.addr,t)}function Og(i,t,e){const n=this.cache,s=t.length,o=Nc(e,s);ln(n,o)||(i.uniform1iv(this.addr,o),un(n,o));for(let a=0;a!==s;++a)e.setTexture2D(t[a]||hf,o[a])}function zg(i,t,e){const n=this.cache,s=t.length,o=Nc(e,s);ln(n,o)||(i.uniform1iv(this.addr,o),un(n,o));for(let a=0;a!==s;++a)e.setTexture3D(t[a]||pf,o[a])}function Hg(i,t,e){const n=this.cache,s=t.length,o=Nc(e,s);ln(n,o)||(i.uniform1iv(this.addr,o),un(n,o));for(let a=0;a!==s;++a)e.setTextureCube(t[a]||mf,o[a])}function kg(i,t,e){const n=this.cache,s=t.length,o=Nc(e,s);ln(n,o)||(i.uniform1iv(this.addr,o),un(n,o));for(let a=0;a!==s;++a)e.setTexture2DArray(t[a]||ff,o[a])}function Vg(i){switch(i){case 5126:return Eg;case 35664:return Ag;case 35665:return Rg;case 35666:return bg;case 35674:return Cg;case 35675:return wg;case 35676:return Lg;case 5124:case 35670:return Pg;case 35667:case 35671:return Ig;case 35668:case 35672:return Dg;case 35669:case 35673:return Ug;case 5125:return Bg;case 36294:return Ng;case 36295:return Fg;case 36296:return Gg;case 35678:case 36198:case 36298:case 36306:case 35682:return Og;case 35679:case 36299:case 36307:return zg;case 35680:case 36300:case 36308:case 36293:return Hg;case 36289:case 36303:case 36311:case 36292:return kg}}class Wg{constructor(t,e,n){this.id=t,this.addr=n,this.cache=[],this.type=e.type,this.setValue=Tg(e.type)}}class Yg{constructor(t,e,n){this.id=t,this.addr=n,this.cache=[],this.type=e.type,this.size=e.size,this.setValue=Vg(e.type)}}class Kg{constructor(t){this.id=t,this.seq=[],this.map={}}setValue(t,e,n){const s=this.seq;for(let o=0,a=s.length;o!==a;++o){const r=s[o];r.setValue(t,e[r.id],n)}}}const Sl=/(\w+)(\])?(\[|\.)?/g;function Fd(i,t){i.seq.push(t),i.map[t.id]=t}function Xg(i,t,e){const n=i.name,s=n.length;for(Sl.lastIndex=0;;){const o=Sl.exec(n),a=Sl.lastIndex;let r=o[1];const c=o[2]==="]",l=o[3];if(c&&(r=r|0),l===void 0||l==="["&&a+2===s){Fd(e,l===void 0?new Wg(r,i,t):new Yg(r,i,t));break}else{let d=e.map[r];d===void 0&&(d=new Kg(r),Fd(e,d)),e=d}}}class vc{constructor(t,e){this.seq=[],this.map={};const n=t.getProgramParameter(e,t.ACTIVE_UNIFORMS);for(let s=0;s<n;++s){const o=t.getActiveUniform(e,s),a=t.getUniformLocation(e,o.name);Xg(o,a,this)}}setValue(t,e,n,s){const o=this.map[e];o!==void 0&&o.setValue(t,n,s)}setOptional(t,e,n){const s=e[n];s!==void 0&&this.setValue(t,n,s)}static upload(t,e,n,s){for(let o=0,a=e.length;o!==a;++o){const r=e[o],c=n[r.id];c.needsUpdate!==!1&&r.setValue(t,c.value,s)}}static seqWithValue(t,e){const n=[];for(let s=0,o=t.length;s!==o;++s){const a=t[s];a.id in e&&n.push(a)}return n}}function Gd(i,t,e){const n=i.createShader(t);return i.shaderSource(n,e),i.compileShader(n),n}const qg=37297;let $g=0;function Zg(i,t){const e=i.split(`
`),n=[],s=Math.max(t-6,0),o=Math.min(t+6,e.length);for(let a=s;a<o;a++){const r=a+1;n.push(`${r===t?">":" "} ${r}: ${e[a]}`)}return n.join(`
`)}const Od=new ie;function Qg(i){fe._getMatrix(Od,fe.workingColorSpace,i);const t=`mat3( ${Od.elements.map(e=>e.toFixed(4))} )`;switch(fe.getTransfer(i)){case Sc:return[t,"LinearTransferOETF"];case Ee:return[t,"sRGBTransferOETF"];default:return console.warn("THREE.WebGLProgram: Unsupported color space: ",i),[t,"LinearTransferOETF"]}}function zd(i,t,e){const n=i.getShaderParameter(t,i.COMPILE_STATUS),s=i.getShaderInfoLog(t).trim();if(n&&s==="")return"";const o=/ERROR: 0:(\d+)/.exec(s);if(o){const a=parseInt(o[1]);return e.toUpperCase()+`

`+s+`

`+Zg(i.getShaderSource(t),a)}else return s}function jg(i,t){const e=Qg(t);return[`vec4 ${i}( vec4 value ) {`,`	return ${e[1]}( vec4( value.rgb * ${e[0]}, value.a ) );`,"}"].join(`
`)}function Jg(i,t){let e;switch(t){case 1:e="Linear";break;case 2:e="Reinhard";break;case 3:e="Cineon";break;case 4:e="ACESFilmic";break;case 6:e="AgX";break;case 7:e="Neutral";break;case 5:e="Custom";break;default:console.warn("THREE.WebGLProgram: Unsupported toneMapping:",t),e="Linear"}return"vec3 "+i+"( vec3 color ) { return "+e+"ToneMapping( color ); }"}const Ha=new D;function t_(){fe.getLuminanceCoefficients(Ha);const i=Ha.x.toFixed(4),t=Ha.y.toFixed(4),e=Ha.z.toFixed(4);return["float luminance( const in vec3 rgb ) {",`	const vec3 weights = vec3( ${i}, ${t}, ${e} );`,"	return dot( weights, rgb );","}"].join(`
`)}function e_(i){return[i.extensionClipCullDistance?"#extension GL_ANGLE_clip_cull_distance : require":"",i.extensionMultiDraw?"#extension GL_ANGLE_multi_draw : require":""].filter(Kr).join(`
`)}function n_(i){const t=[];for(const e in i){const n=i[e];n!==!1&&t.push("#define "+e+" "+n)}return t.join(`
`)}function i_(i,t){const e={},n=i.getProgramParameter(t,i.ACTIVE_ATTRIBUTES);for(let s=0;s<n;s++){const o=i.getActiveAttrib(t,s),a=o.name;let r=1;o.type===i.FLOAT_MAT2&&(r=2),o.type===i.FLOAT_MAT3&&(r=3),o.type===i.FLOAT_MAT4&&(r=4),e[a]={type:o.type,location:i.getAttribLocation(t,a),locationSize:r}}return e}function Kr(i){return i!==""}function Hd(i,t){const e=t.numSpotLightShadows+t.numSpotLightMaps-t.numSpotLightShadowsWithMaps;return i.replace(/NUM_DIR_LIGHTS/g,t.numDirLights).replace(/NUM_SPOT_LIGHTS/g,t.numSpotLights).replace(/NUM_SPOT_LIGHT_MAPS/g,t.numSpotLightMaps).replace(/NUM_SPOT_LIGHT_COORDS/g,e).replace(/NUM_RECT_AREA_LIGHTS/g,t.numRectAreaLights).replace(/NUM_POINT_LIGHTS/g,t.numPointLights).replace(/NUM_HEMI_LIGHTS/g,t.numHemiLights).replace(/NUM_DIR_LIGHT_SHADOWS/g,t.numDirLightShadows).replace(/NUM_SPOT_LIGHT_SHADOWS_WITH_MAPS/g,t.numSpotLightShadowsWithMaps).replace(/NUM_SPOT_LIGHT_SHADOWS/g,t.numSpotLightShadows).replace(/NUM_POINT_LIGHT_SHADOWS/g,t.numPointLightShadows)}function kd(i,t){return i.replace(/NUM_CLIPPING_PLANES/g,t.numClippingPlanes).replace(/UNION_CLIPPING_PLANES/g,t.numClippingPlanes-t.numClipIntersection)}const s_=/^[ \t]*#include +<([\w\d./]+)>/gm;function ru(i){return i.replace(s_,r_)}const o_=new Map;function r_(i,t){let e=re[t];if(e===void 0){const n=o_.get(t);if(n!==void 0)e=re[n],console.warn('THREE.WebGLRenderer: Shader chunk "%s" has been deprecated. Use "%s" instead.',t,n);else throw new Error("Can not resolve #include <"+t+">")}return ru(e)}const a_=/#pragma unroll_loop_start\s+for\s*\(\s*int\s+i\s*=\s*(\d+)\s*;\s*i\s*<\s*(\d+)\s*;\s*i\s*\+\+\s*\)\s*{([\s\S]+?)}\s+#pragma unroll_loop_end/g;function Vd(i){return i.replace(a_,c_)}function c_(i,t,e,n){let s="";for(let o=parseInt(t);o<parseInt(e);o++)s+=n.replace(/\[\s*i\s*\]/g,"[ "+o+" ]").replace(/UNROLLED_LOOP_INDEX/g,o);return s}function Wd(i){let t=`precision ${i.precision} float;
	precision ${i.precision} int;
	precision ${i.precision} sampler2D;
	precision ${i.precision} samplerCube;
	precision ${i.precision} sampler3D;
	precision ${i.precision} sampler2DArray;
	precision ${i.precision} sampler2DShadow;
	precision ${i.precision} samplerCubeShadow;
	precision ${i.precision} sampler2DArrayShadow;
	precision ${i.precision} isampler2D;
	precision ${i.precision} isampler3D;
	precision ${i.precision} isamplerCube;
	precision ${i.precision} isampler2DArray;
	precision ${i.precision} usampler2D;
	precision ${i.precision} usampler3D;
	precision ${i.precision} usamplerCube;
	precision ${i.precision} usampler2DArray;
	`;return i.precision==="highp"?t+=`
#define HIGH_PRECISION`:i.precision==="mediump"?t+=`
#define MEDIUM_PRECISION`:i.precision==="lowp"&&(t+=`
#define LOW_PRECISION`),t}function l_(i){let t="SHADOWMAP_TYPE_BASIC";return i.shadowMapType===1?t="SHADOWMAP_TYPE_PCF":i.shadowMapType===2?t="SHADOWMAP_TYPE_PCF_SOFT":i.shadowMapType===3&&(t="SHADOWMAP_TYPE_VSM"),t}function u_(i){let t="ENVMAP_TYPE_CUBE";if(i.envMap)switch(i.envMapMode){case 301:case 302:t="ENVMAP_TYPE_CUBE";break;case 306:t="ENVMAP_TYPE_CUBE_UV";break}return t}function d_(i){let t="ENVMAP_MODE_REFLECTION";if(i.envMap)switch(i.envMapMode){case 302:t="ENVMAP_MODE_REFRACTION";break}return t}function h_(i){let t="ENVMAP_BLENDING_NONE";if(i.envMap)switch(i.combine){case 0:t="ENVMAP_BLENDING_MULTIPLY";break;case 1:t="ENVMAP_BLENDING_MIX";break;case 2:t="ENVMAP_BLENDING_ADD";break}return t}function f_(i){const t=i.envMapCubeUVHeight;if(t===null)return null;const e=Math.log2(t)-2,n=1/t;return{texelWidth:1/(3*Math.max(Math.pow(2,e),112)),texelHeight:n,maxMip:e}}function p_(i,t,e,n){const s=i.getContext(),o=e.defines;let a=e.vertexShader,r=e.fragmentShader;const c=l_(e),l=u_(e),u=d_(e),d=h_(e),f=f_(e),h=e_(e),p=n_(o),_=s.createProgram();let m,g,S=e.glslVersion?"#version "+e.glslVersion+`
`:"";e.isRawShaderMaterial?(m=["#define SHADER_TYPE "+e.shaderType,"#define SHADER_NAME "+e.shaderName,p].filter(Kr).join(`
`),m.length>0&&(m+=`
`),g=["#define SHADER_TYPE "+e.shaderType,"#define SHADER_NAME "+e.shaderName,p].filter(Kr).join(`
`),g.length>0&&(g+=`
`)):(m=[Wd(e),"#define SHADER_TYPE "+e.shaderType,"#define SHADER_NAME "+e.shaderName,p,e.extensionClipCullDistance?"#define USE_CLIP_DISTANCE":"",e.batching?"#define USE_BATCHING":"",e.batchingColor?"#define USE_BATCHING_COLOR":"",e.instancing?"#define USE_INSTANCING":"",e.instancingColor?"#define USE_INSTANCING_COLOR":"",e.instancingMorph?"#define USE_INSTANCING_MORPH":"",e.useFog&&e.fog?"#define USE_FOG":"",e.useFog&&e.fogExp2?"#define FOG_EXP2":"",e.map?"#define USE_MAP":"",e.envMap?"#define USE_ENVMAP":"",e.envMap?"#define "+u:"",e.lightMap?"#define USE_LIGHTMAP":"",e.aoMap?"#define USE_AOMAP":"",e.bumpMap?"#define USE_BUMPMAP":"",e.normalMap?"#define USE_NORMALMAP":"",e.normalMapObjectSpace?"#define USE_NORMALMAP_OBJECTSPACE":"",e.normalMapTangentSpace?"#define USE_NORMALMAP_TANGENTSPACE":"",e.displacementMap?"#define USE_DISPLACEMENTMAP":"",e.emissiveMap?"#define USE_EMISSIVEMAP":"",e.anisotropy?"#define USE_ANISOTROPY":"",e.anisotropyMap?"#define USE_ANISOTROPYMAP":"",e.clearcoatMap?"#define USE_CLEARCOATMAP":"",e.clearcoatRoughnessMap?"#define USE_CLEARCOAT_ROUGHNESSMAP":"",e.clearcoatNormalMap?"#define USE_CLEARCOAT_NORMALMAP":"",e.iridescenceMap?"#define USE_IRIDESCENCEMAP":"",e.iridescenceThicknessMap?"#define USE_IRIDESCENCE_THICKNESSMAP":"",e.specularMap?"#define USE_SPECULARMAP":"",e.specularColorMap?"#define USE_SPECULAR_COLORMAP":"",e.specularIntensityMap?"#define USE_SPECULAR_INTENSITYMAP":"",e.roughnessMap?"#define USE_ROUGHNESSMAP":"",e.metalnessMap?"#define USE_METALNESSMAP":"",e.alphaMap?"#define USE_ALPHAMAP":"",e.alphaHash?"#define USE_ALPHAHASH":"",e.transmission?"#define USE_TRANSMISSION":"",e.transmissionMap?"#define USE_TRANSMISSIONMAP":"",e.thicknessMap?"#define USE_THICKNESSMAP":"",e.sheenColorMap?"#define USE_SHEEN_COLORMAP":"",e.sheenRoughnessMap?"#define USE_SHEEN_ROUGHNESSMAP":"",e.mapUv?"#define MAP_UV "+e.mapUv:"",e.alphaMapUv?"#define ALPHAMAP_UV "+e.alphaMapUv:"",e.lightMapUv?"#define LIGHTMAP_UV "+e.lightMapUv:"",e.aoMapUv?"#define AOMAP_UV "+e.aoMapUv:"",e.emissiveMapUv?"#define EMISSIVEMAP_UV "+e.emissiveMapUv:"",e.bumpMapUv?"#define BUMPMAP_UV "+e.bumpMapUv:"",e.normalMapUv?"#define NORMALMAP_UV "+e.normalMapUv:"",e.displacementMapUv?"#define DISPLACEMENTMAP_UV "+e.displacementMapUv:"",e.metalnessMapUv?"#define METALNESSMAP_UV "+e.metalnessMapUv:"",e.roughnessMapUv?"#define ROUGHNESSMAP_UV "+e.roughnessMapUv:"",e.anisotropyMapUv?"#define ANISOTROPYMAP_UV "+e.anisotropyMapUv:"",e.clearcoatMapUv?"#define CLEARCOATMAP_UV "+e.clearcoatMapUv:"",e.clearcoatNormalMapUv?"#define CLEARCOAT_NORMALMAP_UV "+e.clearcoatNormalMapUv:"",e.clearcoatRoughnessMapUv?"#define CLEARCOAT_ROUGHNESSMAP_UV "+e.clearcoatRoughnessMapUv:"",e.iridescenceMapUv?"#define IRIDESCENCEMAP_UV "+e.iridescenceMapUv:"",e.iridescenceThicknessMapUv?"#define IRIDESCENCE_THICKNESSMAP_UV "+e.iridescenceThicknessMapUv:"",e.sheenColorMapUv?"#define SHEEN_COLORMAP_UV "+e.sheenColorMapUv:"",e.sheenRoughnessMapUv?"#define SHEEN_ROUGHNESSMAP_UV "+e.sheenRoughnessMapUv:"",e.specularMapUv?"#define SPECULARMAP_UV "+e.specularMapUv:"",e.specularColorMapUv?"#define SPECULAR_COLORMAP_UV "+e.specularColorMapUv:"",e.specularIntensityMapUv?"#define SPECULAR_INTENSITYMAP_UV "+e.specularIntensityMapUv:"",e.transmissionMapUv?"#define TRANSMISSIONMAP_UV "+e.transmissionMapUv:"",e.thicknessMapUv?"#define THICKNESSMAP_UV "+e.thicknessMapUv:"",e.vertexTangents&&e.flatShading===!1?"#define USE_TANGENT":"",e.vertexColors?"#define USE_COLOR":"",e.vertexAlphas?"#define USE_COLOR_ALPHA":"",e.vertexUv1s?"#define USE_UV1":"",e.vertexUv2s?"#define USE_UV2":"",e.vertexUv3s?"#define USE_UV3":"",e.pointsUvs?"#define USE_POINTS_UV":"",e.flatShading?"#define FLAT_SHADED":"",e.skinning?"#define USE_SKINNING":"",e.morphTargets?"#define USE_MORPHTARGETS":"",e.morphNormals&&e.flatShading===!1?"#define USE_MORPHNORMALS":"",e.morphColors?"#define USE_MORPHCOLORS":"",e.morphTargetsCount>0?"#define MORPHTARGETS_TEXTURE_STRIDE "+e.morphTextureStride:"",e.morphTargetsCount>0?"#define MORPHTARGETS_COUNT "+e.morphTargetsCount:"",e.doubleSided?"#define DOUBLE_SIDED":"",e.flipSided?"#define FLIP_SIDED":"",e.shadowMapEnabled?"#define USE_SHADOWMAP":"",e.shadowMapEnabled?"#define "+c:"",e.sizeAttenuation?"#define USE_SIZEATTENUATION":"",e.numLightProbes>0?"#define USE_LIGHT_PROBES":"",e.logarithmicDepthBuffer?"#define USE_LOGDEPTHBUF":"",e.reverseDepthBuffer?"#define USE_REVERSEDEPTHBUF":"","uniform mat4 modelMatrix;","uniform mat4 modelViewMatrix;","uniform mat4 projectionMatrix;","uniform mat4 viewMatrix;","uniform mat3 normalMatrix;","uniform vec3 cameraPosition;","uniform bool isOrthographic;","#ifdef USE_INSTANCING","	attribute mat4 instanceMatrix;","#endif","#ifdef USE_INSTANCING_COLOR","	attribute vec3 instanceColor;","#endif","#ifdef USE_INSTANCING_MORPH","	uniform sampler2D morphTexture;","#endif","attribute vec3 position;","attribute vec3 normal;","attribute vec2 uv;","#ifdef USE_UV1","	attribute vec2 uv1;","#endif","#ifdef USE_UV2","	attribute vec2 uv2;","#endif","#ifdef USE_UV3","	attribute vec2 uv3;","#endif","#ifdef USE_TANGENT","	attribute vec4 tangent;","#endif","#if defined( USE_COLOR_ALPHA )","	attribute vec4 color;","#elif defined( USE_COLOR )","	attribute vec3 color;","#endif","#ifdef USE_SKINNING","	attribute vec4 skinIndex;","	attribute vec4 skinWeight;","#endif",`
`].filter(Kr).join(`
`),g=[Wd(e),"#define SHADER_TYPE "+e.shaderType,"#define SHADER_NAME "+e.shaderName,p,e.useFog&&e.fog?"#define USE_FOG":"",e.useFog&&e.fogExp2?"#define FOG_EXP2":"",e.alphaToCoverage?"#define ALPHA_TO_COVERAGE":"",e.map?"#define USE_MAP":"",e.matcap?"#define USE_MATCAP":"",e.envMap?"#define USE_ENVMAP":"",e.envMap?"#define "+l:"",e.envMap?"#define "+u:"",e.envMap?"#define "+d:"",f?"#define CUBEUV_TEXEL_WIDTH "+f.texelWidth:"",f?"#define CUBEUV_TEXEL_HEIGHT "+f.texelHeight:"",f?"#define CUBEUV_MAX_MIP "+f.maxMip+".0":"",e.lightMap?"#define USE_LIGHTMAP":"",e.aoMap?"#define USE_AOMAP":"",e.bumpMap?"#define USE_BUMPMAP":"",e.normalMap?"#define USE_NORMALMAP":"",e.normalMapObjectSpace?"#define USE_NORMALMAP_OBJECTSPACE":"",e.normalMapTangentSpace?"#define USE_NORMALMAP_TANGENTSPACE":"",e.emissiveMap?"#define USE_EMISSIVEMAP":"",e.anisotropy?"#define USE_ANISOTROPY":"",e.anisotropyMap?"#define USE_ANISOTROPYMAP":"",e.clearcoat?"#define USE_CLEARCOAT":"",e.clearcoatMap?"#define USE_CLEARCOATMAP":"",e.clearcoatRoughnessMap?"#define USE_CLEARCOAT_ROUGHNESSMAP":"",e.clearcoatNormalMap?"#define USE_CLEARCOAT_NORMALMAP":"",e.dispersion?"#define USE_DISPERSION":"",e.iridescence?"#define USE_IRIDESCENCE":"",e.iridescenceMap?"#define USE_IRIDESCENCEMAP":"",e.iridescenceThicknessMap?"#define USE_IRIDESCENCE_THICKNESSMAP":"",e.specularMap?"#define USE_SPECULARMAP":"",e.specularColorMap?"#define USE_SPECULAR_COLORMAP":"",e.specularIntensityMap?"#define USE_SPECULAR_INTENSITYMAP":"",e.roughnessMap?"#define USE_ROUGHNESSMAP":"",e.metalnessMap?"#define USE_METALNESSMAP":"",e.alphaMap?"#define USE_ALPHAMAP":"",e.alphaTest?"#define USE_ALPHATEST":"",e.alphaHash?"#define USE_ALPHAHASH":"",e.sheen?"#define USE_SHEEN":"",e.sheenColorMap?"#define USE_SHEEN_COLORMAP":"",e.sheenRoughnessMap?"#define USE_SHEEN_ROUGHNESSMAP":"",e.transmission?"#define USE_TRANSMISSION":"",e.transmissionMap?"#define USE_TRANSMISSIONMAP":"",e.thicknessMap?"#define USE_THICKNESSMAP":"",e.vertexTangents&&e.flatShading===!1?"#define USE_TANGENT":"",e.vertexColors||e.instancingColor||e.batchingColor?"#define USE_COLOR":"",e.vertexAlphas?"#define USE_COLOR_ALPHA":"",e.vertexUv1s?"#define USE_UV1":"",e.vertexUv2s?"#define USE_UV2":"",e.vertexUv3s?"#define USE_UV3":"",e.pointsUvs?"#define USE_POINTS_UV":"",e.gradientMap?"#define USE_GRADIENTMAP":"",e.flatShading?"#define FLAT_SHADED":"",e.doubleSided?"#define DOUBLE_SIDED":"",e.flipSided?"#define FLIP_SIDED":"",e.shadowMapEnabled?"#define USE_SHADOWMAP":"",e.shadowMapEnabled?"#define "+c:"",e.premultipliedAlpha?"#define PREMULTIPLIED_ALPHA":"",e.numLightProbes>0?"#define USE_LIGHT_PROBES":"",e.decodeVideoTexture?"#define DECODE_VIDEO_TEXTURE":"",e.decodeVideoTextureEmissive?"#define DECODE_VIDEO_TEXTURE_EMISSIVE":"",e.logarithmicDepthBuffer?"#define USE_LOGDEPTHBUF":"",e.reverseDepthBuffer?"#define USE_REVERSEDEPTHBUF":"","uniform mat4 viewMatrix;","uniform vec3 cameraPosition;","uniform bool isOrthographic;",e.toneMapping!==0?"#define TONE_MAPPING":"",e.toneMapping!==0?re.tonemapping_pars_fragment:"",e.toneMapping!==0?Jg("toneMapping",e.toneMapping):"",e.dithering?"#define DITHERING":"",e.opaque?"#define OPAQUE":"",re.colorspace_pars_fragment,jg("linearToOutputTexel",e.outputColorSpace),t_(),e.useDepthPacking?"#define DEPTH_PACKING "+e.depthPacking:"",`
`].filter(Kr).join(`
`)),a=ru(a),a=Hd(a,e),a=kd(a,e),r=ru(r),r=Hd(r,e),r=kd(r,e),a=Vd(a),r=Vd(r),e.isRawShaderMaterial!==!0&&(S=`#version 300 es
`,m=[h,"#define attribute in","#define varying out","#define texture2D texture"].join(`
`)+`
`+m,g=["#define varying in",e.glslVersion===zu?"":"layout(location = 0) out highp vec4 pc_fragColor;",e.glslVersion===zu?"":"#define gl_FragColor pc_fragColor","#define gl_FragDepthEXT gl_FragDepth","#define texture2D texture","#define textureCube texture","#define texture2DProj textureProj","#define texture2DLodEXT textureLod","#define texture2DProjLodEXT textureProjLod","#define textureCubeLodEXT textureLod","#define texture2DGradEXT textureGrad","#define texture2DProjGradEXT textureProjGrad","#define textureCubeGradEXT textureGrad"].join(`
`)+`
`+g);const x=S+m+a,M=S+g+r,I=Gd(s,s.VERTEX_SHADER,x),P=Gd(s,s.FRAGMENT_SHADER,M);s.attachShader(_,I),s.attachShader(_,P),e.index0AttributeName!==void 0?s.bindAttribLocation(_,0,e.index0AttributeName):e.morphTargets===!0&&s.bindAttribLocation(_,0,"position"),s.linkProgram(_);function U(b){if(i.debug.checkShaderErrors){const E=s.getProgramInfoLog(_).trim(),y=s.getShaderInfoLog(I).trim(),v=s.getShaderInfoLog(P).trim();let C=!0,G=!0;if(s.getProgramParameter(_,s.LINK_STATUS)===!1)if(C=!1,typeof i.debug.onShaderError=="function")i.debug.onShaderError(s,_,I,P);else{const N=zd(s,I,"vertex"),R=zd(s,P,"fragment");console.error("THREE.WebGLProgram: Shader Error "+s.getError()+" - VALIDATE_STATUS "+s.getProgramParameter(_,s.VALIDATE_STATUS)+`

Material Name: `+b.name+`
Material Type: `+b.type+`

Program Info Log: `+E+`
`+N+`
`+R)}else E!==""?console.warn("THREE.WebGLProgram: Program Info Log:",E):(y===""||v==="")&&(G=!1);G&&(b.diagnostics={runnable:C,programLog:E,vertexShader:{log:y,prefix:m},fragmentShader:{log:v,prefix:g}})}s.deleteShader(I),s.deleteShader(P),w=new vc(s,_),T=i_(s,_)}let w;this.getUniforms=function(){return w===void 0&&U(this),w};let T;this.getAttributes=function(){return T===void 0&&U(this),T};let A=e.rendererExtensionParallelShaderCompile===!1;return this.isReady=function(){return A===!1&&(A=s.getProgramParameter(_,qg)),A},this.destroy=function(){n.releaseStatesOfProgram(this),s.deleteProgram(_),this.program=void 0},this.type=e.shaderType,this.name=e.shaderName,this.id=$g++,this.cacheKey=t,this.usedTimes=1,this.program=_,this.vertexShader=I,this.fragmentShader=P,this}let m_=0;class g_{constructor(){this.shaderCache=new Map,this.materialCache=new Map}update(t){const e=t.vertexShader,n=t.fragmentShader,s=this._getShaderStage(e),o=this._getShaderStage(n),a=this._getShaderCacheForMaterial(t);return a.has(s)===!1&&(a.add(s),s.usedTimes++),a.has(o)===!1&&(a.add(o),o.usedTimes++),this}remove(t){const e=this.materialCache.get(t);for(const n of e)n.usedTimes--,n.usedTimes===0&&this.shaderCache.delete(n.code);return this.materialCache.delete(t),this}getVertexShaderID(t){return this._getShaderStage(t.vertexShader).id}getFragmentShaderID(t){return this._getShaderStage(t.fragmentShader).id}dispose(){this.shaderCache.clear(),this.materialCache.clear()}_getShaderCacheForMaterial(t){const e=this.materialCache;let n=e.get(t);return n===void 0&&(n=new Set,e.set(t,n)),n}_getShaderStage(t){const e=this.shaderCache;let n=e.get(t);return n===void 0&&(n=new __(t),e.set(t,n)),n}}class __{constructor(t){this.id=m_++,this.code=t,this.usedTimes=0}}function v_(i,t,e,n,s,o,a){const r=new mu,c=new g_,l=new Set,u=[],d=s.logarithmicDepthBuffer,f=s.vertexTextures;let h=s.precision;const p={MeshDepthMaterial:"depth",MeshDistanceMaterial:"distanceRGBA",MeshNormalMaterial:"normal",MeshBasicMaterial:"basic",MeshLambertMaterial:"lambert",MeshPhongMaterial:"phong",MeshToonMaterial:"toon",MeshStandardMaterial:"physical",MeshPhysicalMaterial:"physical",MeshMatcapMaterial:"matcap",LineBasicMaterial:"basic",LineDashedMaterial:"dashed",PointsMaterial:"points",ShadowMaterial:"shadow",SpriteMaterial:"sprite"};function _(T){return l.add(T),T===0?"uv":`uv${T}`}function m(T,A,b,E,y){const v=E.fog,C=y.geometry,G=T.isMeshStandardMaterial?E.environment:null,N=(T.isMeshStandardMaterial?e:t).get(T.envMap||G),R=N&&N.mapping===306?N.image.height:null,L=p[T.type];T.precision!==null&&(h=s.getMaxPrecision(T.precision),h!==T.precision&&console.warn("THREE.WebGLProgram.getParameters:",T.precision,"not supported, using",h,"instead."));const F=C.morphAttributes.position||C.morphAttributes.normal||C.morphAttributes.color,Y=F!==void 0?F.length:0;let H=0;C.morphAttributes.position!==void 0&&(H=1),C.morphAttributes.normal!==void 0&&(H=2),C.morphAttributes.color!==void 0&&(H=3);let k,z,q,J;if(L){const Vt=es[L];k=Vt.vertexShader,z=Vt.fragmentShader}else k=T.vertexShader,z=T.fragmentShader,c.update(T),q=c.getVertexShaderID(T),J=c.getFragmentShaderID(T);const j=i.getRenderTarget(),rt=i.state.buffers.depth.getReversed(),ft=y.isInstancedMesh===!0,vt=y.isBatchedMesh===!0,dt=!!T.map,lt=!!T.matcap,gt=!!N,V=!!T.aoMap,Ct=!!T.lightMap,_t=!!T.bumpMap,Mt=!!T.normalMap,xt=!!T.displacementMap,Gt=!!T.emissiveMap,Rt=!!T.metalnessMap,W=!!T.roughnessMap,B=T.anisotropy>0,nt=T.clearcoat>0,Q=T.dispersion>0,tt=T.iridescence>0,$=T.sheen>0,pt=T.transmission>0,ut=B&&!!T.anisotropyMap,ht=nt&&!!T.clearcoatMap,Tt=nt&&!!T.clearcoatNormalMap,K=nt&&!!T.clearcoatRoughnessMap,st=tt&&!!T.iridescenceMap,St=tt&&!!T.iridescenceThicknessMap,Ot=$&&!!T.sheenColorMap,yt=$&&!!T.sheenRoughnessMap,Zt=!!T.specularMap,Lt=!!T.specularColorMap,jt=!!T.specularIntensityMap,Z=pt&&!!T.transmissionMap,At=pt&&!!T.thicknessMap,ot=!!T.gradientMap,mt=!!T.alphaMap,Ut=T.alphaTest>0,Dt=!!T.alphaHash,Jt=!!T.extensions;let Kt=0;T.toneMapped&&(j===null||j.isXRRenderTarget===!0)&&(Kt=i.toneMapping);const Yt={shaderID:L,shaderType:T.type,shaderName:T.name,vertexShader:k,fragmentShader:z,defines:T.defines,customVertexShaderID:q,customFragmentShaderID:J,isRawShaderMaterial:T.isRawShaderMaterial===!0,glslVersion:T.glslVersion,precision:h,batching:vt,batchingColor:vt&&y._colorsTexture!==null,instancing:ft,instancingColor:ft&&y.instanceColor!==null,instancingMorph:ft&&y.morphTexture!==null,supportsVertexTextures:f,outputColorSpace:j===null?i.outputColorSpace:j.isXRRenderTarget===!0?j.texture.colorSpace:ar,alphaToCoverage:!!T.alphaToCoverage,map:dt,matcap:lt,envMap:gt,envMapMode:gt&&N.mapping,envMapCubeUVHeight:R,aoMap:V,lightMap:Ct,bumpMap:_t,normalMap:Mt,displacementMap:f&&xt,emissiveMap:Gt,normalMapObjectSpace:Mt&&T.normalMapType===1,normalMapTangentSpace:Mt&&T.normalMapType===0,metalnessMap:Rt,roughnessMap:W,anisotropy:B,anisotropyMap:ut,clearcoat:nt,clearcoatMap:ht,clearcoatNormalMap:Tt,clearcoatRoughnessMap:K,dispersion:Q,iridescence:tt,iridescenceMap:st,iridescenceThicknessMap:St,sheen:$,sheenColorMap:Ot,sheenRoughnessMap:yt,specularMap:Zt,specularColorMap:Lt,specularIntensityMap:jt,transmission:pt,transmissionMap:Z,thicknessMap:At,gradientMap:ot,opaque:T.transparent===!1&&T.blending===1&&T.alphaToCoverage===!1,alphaMap:mt,alphaTest:Ut,alphaHash:Dt,combine:T.combine,mapUv:dt&&_(T.map.channel),aoMapUv:V&&_(T.aoMap.channel),lightMapUv:Ct&&_(T.lightMap.channel),bumpMapUv:_t&&_(T.bumpMap.channel),normalMapUv:Mt&&_(T.normalMap.channel),displacementMapUv:xt&&_(T.displacementMap.channel),emissiveMapUv:Gt&&_(T.emissiveMap.channel),metalnessMapUv:Rt&&_(T.metalnessMap.channel),roughnessMapUv:W&&_(T.roughnessMap.channel),anisotropyMapUv:ut&&_(T.anisotropyMap.channel),clearcoatMapUv:ht&&_(T.clearcoatMap.channel),clearcoatNormalMapUv:Tt&&_(T.clearcoatNormalMap.channel),clearcoatRoughnessMapUv:K&&_(T.clearcoatRoughnessMap.channel),iridescenceMapUv:st&&_(T.iridescenceMap.channel),iridescenceThicknessMapUv:St&&_(T.iridescenceThicknessMap.channel),sheenColorMapUv:Ot&&_(T.sheenColorMap.channel),sheenRoughnessMapUv:yt&&_(T.sheenRoughnessMap.channel),specularMapUv:Zt&&_(T.specularMap.channel),specularColorMapUv:Lt&&_(T.specularColorMap.channel),specularIntensityMapUv:jt&&_(T.specularIntensityMap.channel),transmissionMapUv:Z&&_(T.transmissionMap.channel),thicknessMapUv:At&&_(T.thicknessMap.channel),alphaMapUv:mt&&_(T.alphaMap.channel),vertexTangents:!!C.attributes.tangent&&(Mt||B),vertexColors:T.vertexColors,vertexAlphas:T.vertexColors===!0&&!!C.attributes.color&&C.attributes.color.itemSize===4,pointsUvs:y.isPoints===!0&&!!C.attributes.uv&&(dt||mt),fog:!!v,useFog:T.fog===!0,fogExp2:!!v&&v.isFogExp2,flatShading:T.flatShading===!0,sizeAttenuation:T.sizeAttenuation===!0,logarithmicDepthBuffer:d,reverseDepthBuffer:rt,skinning:y.isSkinnedMesh===!0,morphTargets:C.morphAttributes.position!==void 0,morphNormals:C.morphAttributes.normal!==void 0,morphColors:C.morphAttributes.color!==void 0,morphTargetsCount:Y,morphTextureStride:H,numDirLights:A.directional.length,numPointLights:A.point.length,numSpotLights:A.spot.length,numSpotLightMaps:A.spotLightMap.length,numRectAreaLights:A.rectArea.length,numHemiLights:A.hemi.length,numDirLightShadows:A.directionalShadowMap.length,numPointLightShadows:A.pointShadowMap.length,numSpotLightShadows:A.spotShadowMap.length,numSpotLightShadowsWithMaps:A.numSpotLightShadowsWithMaps,numLightProbes:A.numLightProbes,numClippingPlanes:a.numPlanes,numClipIntersection:a.numIntersection,dithering:T.dithering,shadowMapEnabled:i.shadowMap.enabled&&b.length>0,shadowMapType:i.shadowMap.type,toneMapping:Kt,decodeVideoTexture:dt&&T.map.isVideoTexture===!0&&fe.getTransfer(T.map.colorSpace)===Ee,decodeVideoTextureEmissive:Gt&&T.emissiveMap.isVideoTexture===!0&&fe.getTransfer(T.emissiveMap.colorSpace)===Ee,premultipliedAlpha:T.premultipliedAlpha,doubleSided:T.side===2,flipSided:T.side===1,useDepthPacking:T.depthPacking>=0,depthPacking:T.depthPacking||0,index0AttributeName:T.index0AttributeName,extensionClipCullDistance:Jt&&T.extensions.clipCullDistance===!0&&n.has("WEBGL_clip_cull_distance"),extensionMultiDraw:(Jt&&T.extensions.multiDraw===!0||vt)&&n.has("WEBGL_multi_draw"),rendererExtensionParallelShaderCompile:n.has("KHR_parallel_shader_compile"),customProgramCacheKey:T.customProgramCacheKey()};return Yt.vertexUv1s=l.has(1),Yt.vertexUv2s=l.has(2),Yt.vertexUv3s=l.has(3),l.clear(),Yt}function g(T){const A=[];if(T.shaderID?A.push(T.shaderID):(A.push(T.customVertexShaderID),A.push(T.customFragmentShaderID)),T.defines!==void 0)for(const b in T.defines)A.push(b),A.push(T.defines[b]);return T.isRawShaderMaterial===!1&&(S(A,T),x(A,T),A.push(i.outputColorSpace)),A.push(T.customProgramCacheKey),A.join()}function S(T,A){T.push(A.precision),T.push(A.outputColorSpace),T.push(A.envMapMode),T.push(A.envMapCubeUVHeight),T.push(A.mapUv),T.push(A.alphaMapUv),T.push(A.lightMapUv),T.push(A.aoMapUv),T.push(A.bumpMapUv),T.push(A.normalMapUv),T.push(A.displacementMapUv),T.push(A.emissiveMapUv),T.push(A.metalnessMapUv),T.push(A.roughnessMapUv),T.push(A.anisotropyMapUv),T.push(A.clearcoatMapUv),T.push(A.clearcoatNormalMapUv),T.push(A.clearcoatRoughnessMapUv),T.push(A.iridescenceMapUv),T.push(A.iridescenceThicknessMapUv),T.push(A.sheenColorMapUv),T.push(A.sheenRoughnessMapUv),T.push(A.specularMapUv),T.push(A.specularColorMapUv),T.push(A.specularIntensityMapUv),T.push(A.transmissionMapUv),T.push(A.thicknessMapUv),T.push(A.combine),T.push(A.fogExp2),T.push(A.sizeAttenuation),T.push(A.morphTargetsCount),T.push(A.morphAttributeCount),T.push(A.numDirLights),T.push(A.numPointLights),T.push(A.numSpotLights),T.push(A.numSpotLightMaps),T.push(A.numHemiLights),T.push(A.numRectAreaLights),T.push(A.numDirLightShadows),T.push(A.numPointLightShadows),T.push(A.numSpotLightShadows),T.push(A.numSpotLightShadowsWithMaps),T.push(A.numLightProbes),T.push(A.shadowMapType),T.push(A.toneMapping),T.push(A.numClippingPlanes),T.push(A.numClipIntersection),T.push(A.depthPacking)}function x(T,A){r.disableAll(),A.supportsVertexTextures&&r.enable(0),A.instancing&&r.enable(1),A.instancingColor&&r.enable(2),A.instancingMorph&&r.enable(3),A.matcap&&r.enable(4),A.envMap&&r.enable(5),A.normalMapObjectSpace&&r.enable(6),A.normalMapTangentSpace&&r.enable(7),A.clearcoat&&r.enable(8),A.iridescence&&r.enable(9),A.alphaTest&&r.enable(10),A.vertexColors&&r.enable(11),A.vertexAlphas&&r.enable(12),A.vertexUv1s&&r.enable(13),A.vertexUv2s&&r.enable(14),A.vertexUv3s&&r.enable(15),A.vertexTangents&&r.enable(16),A.anisotropy&&r.enable(17),A.alphaHash&&r.enable(18),A.batching&&r.enable(19),A.dispersion&&r.enable(20),A.batchingColor&&r.enable(21),T.push(r.mask),r.disableAll(),A.fog&&r.enable(0),A.useFog&&r.enable(1),A.flatShading&&r.enable(2),A.logarithmicDepthBuffer&&r.enable(3),A.reverseDepthBuffer&&r.enable(4),A.skinning&&r.enable(5),A.morphTargets&&r.enable(6),A.morphNormals&&r.enable(7),A.morphColors&&r.enable(8),A.premultipliedAlpha&&r.enable(9),A.shadowMapEnabled&&r.enable(10),A.doubleSided&&r.enable(11),A.flipSided&&r.enable(12),A.useDepthPacking&&r.enable(13),A.dithering&&r.enable(14),A.transmission&&r.enable(15),A.sheen&&r.enable(16),A.opaque&&r.enable(17),A.pointsUvs&&r.enable(18),A.decodeVideoTexture&&r.enable(19),A.decodeVideoTextureEmissive&&r.enable(20),A.alphaToCoverage&&r.enable(21),T.push(r.mask)}function M(T){const A=p[T.type];let b;if(A){const E=es[A];b=ns.clone(E.uniforms)}else b=T.uniforms;return b}function I(T,A){let b;for(let E=0,y=u.length;E<y;E++){const v=u[E];if(v.cacheKey===A){b=v,++b.usedTimes;break}}return b===void 0&&(b=new p_(i,A,T,o),u.push(b)),b}function P(T){if(--T.usedTimes===0){const A=u.indexOf(T);u[A]=u[u.length-1],u.pop(),T.destroy()}}function U(T){c.remove(T)}function w(){c.dispose()}return{getParameters:m,getProgramCacheKey:g,getUniforms:M,acquireProgram:I,releaseProgram:P,releaseShaderCache:U,programs:u,dispose:w}}function x_(){let i=new WeakMap;function t(a){return i.has(a)}function e(a){let r=i.get(a);return r===void 0&&(r={},i.set(a,r)),r}function n(a){i.delete(a)}function s(a,r,c){i.get(a)[r]=c}function o(){i=new WeakMap}return{has:t,get:e,remove:n,update:s,dispose:o}}function M_(i,t){return i.groupOrder!==t.groupOrder?i.groupOrder-t.groupOrder:i.renderOrder!==t.renderOrder?i.renderOrder-t.renderOrder:i.material.id!==t.material.id?i.material.id-t.material.id:i.z!==t.z?i.z-t.z:i.id-t.id}function Yd(i,t){return i.groupOrder!==t.groupOrder?i.groupOrder-t.groupOrder:i.renderOrder!==t.renderOrder?i.renderOrder-t.renderOrder:i.z!==t.z?t.z-i.z:i.id-t.id}function Kd(){const i=[];let t=0;const e=[],n=[],s=[];function o(){t=0,e.length=0,n.length=0,s.length=0}function a(d,f,h,p,_,m){let g=i[t];return g===void 0?(g={id:d.id,object:d,geometry:f,material:h,groupOrder:p,renderOrder:d.renderOrder,z:_,group:m},i[t]=g):(g.id=d.id,g.object=d,g.geometry=f,g.material=h,g.groupOrder=p,g.renderOrder=d.renderOrder,g.z=_,g.group=m),t++,g}function r(d,f,h,p,_,m){const g=a(d,f,h,p,_,m);h.transmission>0?n.push(g):h.transparent===!0?s.push(g):e.push(g)}function c(d,f,h,p,_,m){const g=a(d,f,h,p,_,m);h.transmission>0?n.unshift(g):h.transparent===!0?s.unshift(g):e.unshift(g)}function l(d,f){e.length>1&&e.sort(d||M_),n.length>1&&n.sort(f||Yd),s.length>1&&s.sort(f||Yd)}function u(){for(let d=t,f=i.length;d<f;d++){const h=i[d];if(h.id===null)break;h.id=null,h.object=null,h.geometry=null,h.material=null,h.group=null}}return{opaque:e,transmissive:n,transparent:s,init:o,push:r,unshift:c,finish:u,sort:l}}function S_(){let i=new WeakMap;function t(n,s){const o=i.get(n);let a;return o===void 0?(a=new Kd,i.set(n,[a])):s>=o.length?(a=new Kd,o.push(a)):a=o[s],a}function e(){i=new WeakMap}return{get:t,dispose:e}}function y_(){const i={};return{get:function(t){if(i[t.id]!==void 0)return i[t.id];let e;switch(t.type){case"DirectionalLight":e={direction:new D,color:new zt};break;case"SpotLight":e={position:new D,direction:new D,color:new zt,distance:0,coneCos:0,penumbraCos:0,decay:0};break;case"PointLight":e={position:new D,color:new zt,distance:0,decay:0};break;case"HemisphereLight":e={direction:new D,skyColor:new zt,groundColor:new zt};break;case"RectAreaLight":e={color:new zt,position:new D,halfWidth:new D,halfHeight:new D};break}return i[t.id]=e,e}}}function T_(){const i={};return{get:function(t){if(i[t.id]!==void 0)return i[t.id];let e;switch(t.type){case"DirectionalLight":e={shadowIntensity:1,shadowBias:0,shadowNormalBias:0,shadowRadius:1,shadowMapSize:new bt};break;case"SpotLight":e={shadowIntensity:1,shadowBias:0,shadowNormalBias:0,shadowRadius:1,shadowMapSize:new bt};break;case"PointLight":e={shadowIntensity:1,shadowBias:0,shadowNormalBias:0,shadowRadius:1,shadowMapSize:new bt,shadowCameraNear:1,shadowCameraFar:1e3};break}return i[t.id]=e,e}}}let E_=0;function A_(i,t){return(t.castShadow?2:0)-(i.castShadow?2:0)+(t.map?1:0)-(i.map?1:0)}function R_(i){const t=new y_,e=T_(),n={version:0,hash:{directionalLength:-1,pointLength:-1,spotLength:-1,rectAreaLength:-1,hemiLength:-1,numDirectionalShadows:-1,numPointShadows:-1,numSpotShadows:-1,numSpotMaps:-1,numLightProbes:-1},ambient:[0,0,0],probe:[],directional:[],directionalShadow:[],directionalShadowMap:[],directionalShadowMatrix:[],spot:[],spotLightMap:[],spotShadow:[],spotShadowMap:[],spotLightMatrix:[],rectArea:[],rectAreaLTC1:null,rectAreaLTC2:null,point:[],pointShadow:[],pointShadowMap:[],pointShadowMatrix:[],hemi:[],numSpotLightShadowsWithMaps:0,numLightProbes:0};for(let l=0;l<9;l++)n.probe.push(new D);const s=new D,o=new Nt,a=new Nt;function r(l){let u=0,d=0,f=0;for(let T=0;T<9;T++)n.probe[T].set(0,0,0);let h=0,p=0,_=0,m=0,g=0,S=0,x=0,M=0,I=0,P=0,U=0;l.sort(A_);for(let T=0,A=l.length;T<A;T++){const b=l[T],E=b.color,y=b.intensity,v=b.distance,C=b.shadow&&b.shadow.map?b.shadow.map.texture:null;if(b.isAmbientLight)u+=E.r*y,d+=E.g*y,f+=E.b*y;else if(b.isLightProbe){for(let G=0;G<9;G++)n.probe[G].addScaledVector(b.sh.coefficients[G],y);U++}else if(b.isDirectionalLight){const G=t.get(b);if(G.color.copy(b.color).multiplyScalar(b.intensity),b.castShadow){const N=b.shadow,R=e.get(b);R.shadowIntensity=N.intensity,R.shadowBias=N.bias,R.shadowNormalBias=N.normalBias,R.shadowRadius=N.radius,R.shadowMapSize=N.mapSize,n.directionalShadow[h]=R,n.directionalShadowMap[h]=C,n.directionalShadowMatrix[h]=b.shadow.matrix,S++}n.directional[h]=G,h++}else if(b.isSpotLight){const G=t.get(b);G.position.setFromMatrixPosition(b.matrixWorld),G.color.copy(E).multiplyScalar(y),G.distance=v,G.coneCos=Math.cos(b.angle),G.penumbraCos=Math.cos(b.angle*(1-b.penumbra)),G.decay=b.decay,n.spot[_]=G;const N=b.shadow;if(b.map&&(n.spotLightMap[I]=b.map,I++,N.updateMatrices(b),b.castShadow&&P++),n.spotLightMatrix[_]=N.matrix,b.castShadow){const R=e.get(b);R.shadowIntensity=N.intensity,R.shadowBias=N.bias,R.shadowNormalBias=N.normalBias,R.shadowRadius=N.radius,R.shadowMapSize=N.mapSize,n.spotShadow[_]=R,n.spotShadowMap[_]=C,M++}_++}else if(b.isRectAreaLight){const G=t.get(b);G.color.copy(E).multiplyScalar(y),G.halfWidth.set(b.width*.5,0,0),G.halfHeight.set(0,b.height*.5,0),n.rectArea[m]=G,m++}else if(b.isPointLight){const G=t.get(b);if(G.color.copy(b.color).multiplyScalar(b.intensity),G.distance=b.distance,G.decay=b.decay,b.castShadow){const N=b.shadow,R=e.get(b);R.shadowIntensity=N.intensity,R.shadowBias=N.bias,R.shadowNormalBias=N.normalBias,R.shadowRadius=N.radius,R.shadowMapSize=N.mapSize,R.shadowCameraNear=N.camera.near,R.shadowCameraFar=N.camera.far,n.pointShadow[p]=R,n.pointShadowMap[p]=C,n.pointShadowMatrix[p]=b.shadow.matrix,x++}n.point[p]=G,p++}else if(b.isHemisphereLight){const G=t.get(b);G.skyColor.copy(b.color).multiplyScalar(y),G.groundColor.copy(b.groundColor).multiplyScalar(y),n.hemi[g]=G,g++}}m>0&&(i.has("OES_texture_float_linear")===!0?(n.rectAreaLTC1=It.LTC_FLOAT_1,n.rectAreaLTC2=It.LTC_FLOAT_2):(n.rectAreaLTC1=It.LTC_HALF_1,n.rectAreaLTC2=It.LTC_HALF_2)),n.ambient[0]=u,n.ambient[1]=d,n.ambient[2]=f;const w=n.hash;(w.directionalLength!==h||w.pointLength!==p||w.spotLength!==_||w.rectAreaLength!==m||w.hemiLength!==g||w.numDirectionalShadows!==S||w.numPointShadows!==x||w.numSpotShadows!==M||w.numSpotMaps!==I||w.numLightProbes!==U)&&(n.directional.length=h,n.spot.length=_,n.rectArea.length=m,n.point.length=p,n.hemi.length=g,n.directionalShadow.length=S,n.directionalShadowMap.length=S,n.pointShadow.length=x,n.pointShadowMap.length=x,n.spotShadow.length=M,n.spotShadowMap.length=M,n.directionalShadowMatrix.length=S,n.pointShadowMatrix.length=x,n.spotLightMatrix.length=M+I-P,n.spotLightMap.length=I,n.numSpotLightShadowsWithMaps=P,n.numLightProbes=U,w.directionalLength=h,w.pointLength=p,w.spotLength=_,w.rectAreaLength=m,w.hemiLength=g,w.numDirectionalShadows=S,w.numPointShadows=x,w.numSpotShadows=M,w.numSpotMaps=I,w.numLightProbes=U,n.version=E_++)}function c(l,u){let d=0,f=0,h=0,p=0,_=0;const m=u.matrixWorldInverse;for(let g=0,S=l.length;g<S;g++){const x=l[g];if(x.isDirectionalLight){const M=n.directional[d];M.direction.setFromMatrixPosition(x.matrixWorld),s.setFromMatrixPosition(x.target.matrixWorld),M.direction.sub(s),M.direction.transformDirection(m),d++}else if(x.isSpotLight){const M=n.spot[h];M.position.setFromMatrixPosition(x.matrixWorld),M.position.applyMatrix4(m),M.direction.setFromMatrixPosition(x.matrixWorld),s.setFromMatrixPosition(x.target.matrixWorld),M.direction.sub(s),M.direction.transformDirection(m),h++}else if(x.isRectAreaLight){const M=n.rectArea[p];M.position.setFromMatrixPosition(x.matrixWorld),M.position.applyMatrix4(m),a.identity(),o.copy(x.matrixWorld),o.premultiply(m),a.extractRotation(o),M.halfWidth.set(x.width*.5,0,0),M.halfHeight.set(0,x.height*.5,0),M.halfWidth.applyMatrix4(a),M.halfHeight.applyMatrix4(a),p++}else if(x.isPointLight){const M=n.point[f];M.position.setFromMatrixPosition(x.matrixWorld),M.position.applyMatrix4(m),f++}else if(x.isHemisphereLight){const M=n.hemi[_];M.direction.setFromMatrixPosition(x.matrixWorld),M.direction.transformDirection(m),_++}}}return{setup:r,setupView:c,state:n}}function Xd(i){const t=new R_(i),e=[],n=[];function s(u){l.camera=u,e.length=0,n.length=0}function o(u){e.push(u)}function a(u){n.push(u)}function r(){t.setup(e)}function c(u){t.setupView(e,u)}const l={lightsArray:e,shadowsArray:n,camera:null,lights:t,transmissionRenderTarget:{}};return{init:s,state:l,setupLights:r,setupLightsView:c,pushLight:o,pushShadow:a}}function b_(i){let t=new WeakMap;function e(s,o=0){const a=t.get(s);let r;return a===void 0?(r=new Xd(i),t.set(s,[r])):o>=a.length?(r=new Xd(i),a.push(r)):r=a[o],r}function n(){t=new WeakMap}return{get:e,dispose:n}}const C_=`void main() {
	gl_Position = vec4( position, 1.0 );
}`,w_=`uniform sampler2D shadow_pass;
uniform vec2 resolution;
uniform float radius;
#include <packing>
void main() {
	const float samples = float( VSM_SAMPLES );
	float mean = 0.0;
	float squared_mean = 0.0;
	float uvStride = samples <= 1.0 ? 0.0 : 2.0 / ( samples - 1.0 );
	float uvStart = samples <= 1.0 ? 0.0 : - 1.0;
	for ( float i = 0.0; i < samples; i ++ ) {
		float uvOffset = uvStart + i * uvStride;
		#ifdef HORIZONTAL_PASS
			vec2 distribution = unpackRGBATo2Half( texture2D( shadow_pass, ( gl_FragCoord.xy + vec2( uvOffset, 0.0 ) * radius ) / resolution ) );
			mean += distribution.x;
			squared_mean += distribution.y * distribution.y + distribution.x * distribution.x;
		#else
			float depth = unpackRGBAToDepth( texture2D( shadow_pass, ( gl_FragCoord.xy + vec2( 0.0, uvOffset ) * radius ) / resolution ) );
			mean += depth;
			squared_mean += depth * depth;
		#endif
	}
	mean = mean / samples;
	squared_mean = squared_mean / samples;
	float std_dev = sqrt( squared_mean - mean * mean );
	gl_FragColor = pack2HalfToRGBA( vec2( mean, std_dev ) );
}`;function L_(i,t,e){let n=new vu;const s=new bt,o=new bt,a=new be,r=new J0({depthPacking:3201}),c=new tp,l={},u=e.maxTextureSize,d={0:1,1:0,2:2},f=new Fe({defines:{VSM_SAMPLES:8},uniforms:{shadow_pass:{value:null},resolution:{value:new bt},radius:{value:4}},vertexShader:C_,fragmentShader:w_}),h=f.clone();h.defines.HORIZONTAL_PASS=1;const p=new dn;p.setAttribute("position",new bi(new Float32Array([-1,-1,.5,3,-1,.5,-1,3,.5]),3));const _=new ve(p,f),m=this;this.enabled=!1,this.autoUpdate=!0,this.needsUpdate=!1,this.type=1;let g=this.type;this.render=function(P,U,w){if(m.enabled===!1||m.autoUpdate===!1&&m.needsUpdate===!1||P.length===0)return;const T=i.getRenderTarget(),A=i.getActiveCubeFace(),b=i.getActiveMipmapLevel(),E=i.state;E.setBlending(0),E.buffers.color.setClear(1,1,1,1),E.buffers.depth.setTest(!0),E.setScissorTest(!1);const y=g!==3&&this.type===3,v=g===3&&this.type!==3;for(let C=0,G=P.length;C<G;C++){const N=P[C],R=N.shadow;if(R===void 0){console.warn("THREE.WebGLShadowMap:",N,"has no shadow.");continue}if(R.autoUpdate===!1&&R.needsUpdate===!1)continue;s.copy(R.mapSize);const L=R.getFrameExtents();if(s.multiply(L),o.copy(R.mapSize),(s.x>u||s.y>u)&&(s.x>u&&(o.x=Math.floor(u/L.x),s.x=o.x*L.x,R.mapSize.x=o.x),s.y>u&&(o.y=Math.floor(u/L.y),s.y=o.y*L.y,R.mapSize.y=o.y)),R.map===null||y===!0||v===!0){const Y=this.type!==3?{minFilter:1003,magFilter:1003}:{};R.map!==null&&R.map.dispose(),R.map=new li(s.x,s.y,Y),R.map.texture.name=N.name+".shadowMap",R.camera.updateProjectionMatrix()}i.setRenderTarget(R.map),i.clear();const F=R.getViewportCount();for(let Y=0;Y<F;Y++){const H=R.getViewport(Y);a.set(o.x*H.x,o.y*H.y,o.x*H.z,o.y*H.w),E.viewport(a),R.updateMatrices(N,Y),n=R.getFrustum(),M(U,w,R.camera,N,this.type)}R.isPointLightShadow!==!0&&this.type===3&&S(R,w),R.needsUpdate=!1}g=this.type,m.needsUpdate=!1,i.setRenderTarget(T,A,b)};function S(P,U){const w=t.update(_);f.defines.VSM_SAMPLES!==P.blurSamples&&(f.defines.VSM_SAMPLES=P.blurSamples,h.defines.VSM_SAMPLES=P.blurSamples,f.needsUpdate=!0,h.needsUpdate=!0),P.mapPass===null&&(P.mapPass=new li(s.x,s.y)),f.uniforms.shadow_pass.value=P.map.texture,f.uniforms.resolution.value=P.mapSize,f.uniforms.radius.value=P.radius,i.setRenderTarget(P.mapPass),i.clear(),i.renderBufferDirect(U,null,w,f,_,null),h.uniforms.shadow_pass.value=P.mapPass.texture,h.uniforms.resolution.value=P.mapSize,h.uniforms.radius.value=P.radius,i.setRenderTarget(P.map),i.clear(),i.renderBufferDirect(U,null,w,h,_,null)}function x(P,U,w,T){let A=null;const b=w.isPointLight===!0?P.customDistanceMaterial:P.customDepthMaterial;if(b!==void 0)A=b;else if(A=w.isPointLight===!0?c:r,i.localClippingEnabled&&U.clipShadows===!0&&Array.isArray(U.clippingPlanes)&&U.clippingPlanes.length!==0||U.displacementMap&&U.displacementScale!==0||U.alphaMap&&U.alphaTest>0||U.map&&U.alphaTest>0){const E=A.uuid,y=U.uuid;let v=l[E];v===void 0&&(v={},l[E]=v);let C=v[y];C===void 0&&(C=A.clone(),v[y]=C,U.addEventListener("dispose",I)),A=C}if(A.visible=U.visible,A.wireframe=U.wireframe,T===3?A.side=U.shadowSide!==null?U.shadowSide:U.side:A.side=U.shadowSide!==null?U.shadowSide:d[U.side],A.alphaMap=U.alphaMap,A.alphaTest=U.alphaTest,A.map=U.map,A.clipShadows=U.clipShadows,A.clippingPlanes=U.clippingPlanes,A.clipIntersection=U.clipIntersection,A.displacementMap=U.displacementMap,A.displacementScale=U.displacementScale,A.displacementBias=U.displacementBias,A.wireframeLinewidth=U.wireframeLinewidth,A.linewidth=U.linewidth,w.isPointLight===!0&&A.isMeshDistanceMaterial===!0){const E=i.properties.get(A);E.light=w}return A}function M(P,U,w,T,A){if(P.visible===!1)return;if(P.layers.test(U.layers)&&(P.isMesh||P.isLine||P.isPoints)&&(P.castShadow||P.receiveShadow&&A===3)&&(!P.frustumCulled||n.intersectsObject(P))){P.modelViewMatrix.multiplyMatrices(w.matrixWorldInverse,P.matrixWorld);const y=t.update(P),v=P.material;if(Array.isArray(v)){const C=y.groups;for(let G=0,N=C.length;G<N;G++){const R=C[G],L=v[R.materialIndex];if(L&&L.visible){const F=x(P,L,T,A);P.onBeforeShadow(i,P,U,w,y,F,R),i.renderBufferDirect(w,null,y,F,P,R),P.onAfterShadow(i,P,U,w,y,F,R)}}}else if(v.visible){const C=x(P,v,T,A);P.onBeforeShadow(i,P,U,w,y,C,null),i.renderBufferDirect(w,null,y,C,P,null),P.onAfterShadow(i,P,U,w,y,C,null)}}const E=P.children;for(let y=0,v=E.length;y<v;y++)M(E[y],U,w,T,A)}function I(P){P.target.removeEventListener("dispose",I);for(const w in l){const T=l[w],A=P.target.uuid;A in T&&(T[A].dispose(),delete T[A])}}}const P_={0:1,2:6,4:7,3:5,1:0,6:2,7:4,5:3};function I_(i,t){function e(){let Z=!1;const At=new be;let ot=null;const mt=new be(0,0,0,0);return{setMask:function(Ut){ot!==Ut&&!Z&&(i.colorMask(Ut,Ut,Ut,Ut),ot=Ut)},setLocked:function(Ut){Z=Ut},setClear:function(Ut,Dt,Jt,Kt,Yt){Yt===!0&&(Ut*=Kt,Dt*=Kt,Jt*=Kt),At.set(Ut,Dt,Jt,Kt),mt.equals(At)===!1&&(i.clearColor(Ut,Dt,Jt,Kt),mt.copy(At))},reset:function(){Z=!1,ot=null,mt.set(-1,0,0,0)}}}function n(){let Z=!1,At=!1,ot=null,mt=null,Ut=null;return{setReversed:function(Dt){if(At!==Dt){const Jt=t.get("EXT_clip_control");At?Jt.clipControlEXT(Jt.LOWER_LEFT_EXT,Jt.ZERO_TO_ONE_EXT):Jt.clipControlEXT(Jt.LOWER_LEFT_EXT,Jt.NEGATIVE_ONE_TO_ONE_EXT);const Kt=Ut;Ut=null,this.setClear(Kt)}At=Dt},getReversed:function(){return At},setTest:function(Dt){Dt?j(i.DEPTH_TEST):rt(i.DEPTH_TEST)},setMask:function(Dt){ot!==Dt&&!Z&&(i.depthMask(Dt),ot=Dt)},setFunc:function(Dt){if(At&&(Dt=P_[Dt]),mt!==Dt){switch(Dt){case 0:i.depthFunc(i.NEVER);break;case 1:i.depthFunc(i.ALWAYS);break;case 2:i.depthFunc(i.LESS);break;case 3:i.depthFunc(i.LEQUAL);break;case 4:i.depthFunc(i.EQUAL);break;case 5:i.depthFunc(i.GEQUAL);break;case 6:i.depthFunc(i.GREATER);break;case 7:i.depthFunc(i.NOTEQUAL);break;default:i.depthFunc(i.LEQUAL)}mt=Dt}},setLocked:function(Dt){Z=Dt},setClear:function(Dt){Ut!==Dt&&(At&&(Dt=1-Dt),i.clearDepth(Dt),Ut=Dt)},reset:function(){Z=!1,ot=null,mt=null,Ut=null,At=!1}}}function s(){let Z=!1,At=null,ot=null,mt=null,Ut=null,Dt=null,Jt=null,Kt=null,Yt=null;return{setTest:function(Vt){Z||(Vt?j(i.STENCIL_TEST):rt(i.STENCIL_TEST))},setMask:function(Vt){At!==Vt&&!Z&&(i.stencilMask(Vt),At=Vt)},setFunc:function(Vt,se,Ge){(ot!==Vt||mt!==se||Ut!==Ge)&&(i.stencilFunc(Vt,se,Ge),ot=Vt,mt=se,Ut=Ge)},setOp:function(Vt,se,Ge){(Dt!==Vt||Jt!==se||Kt!==Ge)&&(i.stencilOp(Vt,se,Ge),Dt=Vt,Jt=se,Kt=Ge)},setLocked:function(Vt){Z=Vt},setClear:function(Vt){Yt!==Vt&&(i.clearStencil(Vt),Yt=Vt)},reset:function(){Z=!1,At=null,ot=null,mt=null,Ut=null,Dt=null,Jt=null,Kt=null,Yt=null}}}const o=new e,a=new n,r=new s,c=new WeakMap,l=new WeakMap;let u={},d={},f=new WeakMap,h=[],p=null,_=!1,m=null,g=null,S=null,x=null,M=null,I=null,P=null,U=new zt(0,0,0),w=0,T=!1,A=null,b=null,E=null,y=null,v=null;const C=i.getParameter(i.MAX_COMBINED_TEXTURE_IMAGE_UNITS);let G=!1,N=0;const R=i.getParameter(i.VERSION);R.indexOf("WebGL")!==-1?(N=parseFloat(/^WebGL (\d)/.exec(R)[1]),G=N>=1):R.indexOf("OpenGL ES")!==-1&&(N=parseFloat(/^OpenGL ES (\d)/.exec(R)[1]),G=N>=2);let L=null,F={};const Y=i.getParameter(i.SCISSOR_BOX),H=i.getParameter(i.VIEWPORT),k=new be().fromArray(Y),z=new be().fromArray(H);function q(Z,At,ot,mt){const Ut=new Uint8Array(4),Dt=i.createTexture();i.bindTexture(Z,Dt),i.texParameteri(Z,i.TEXTURE_MIN_FILTER,i.NEAREST),i.texParameteri(Z,i.TEXTURE_MAG_FILTER,i.NEAREST);for(let Jt=0;Jt<ot;Jt++)Z===i.TEXTURE_3D||Z===i.TEXTURE_2D_ARRAY?i.texImage3D(At,0,i.RGBA,1,1,mt,0,i.RGBA,i.UNSIGNED_BYTE,Ut):i.texImage2D(At+Jt,0,i.RGBA,1,1,0,i.RGBA,i.UNSIGNED_BYTE,Ut);return Dt}const J={};J[i.TEXTURE_2D]=q(i.TEXTURE_2D,i.TEXTURE_2D,1),J[i.TEXTURE_CUBE_MAP]=q(i.TEXTURE_CUBE_MAP,i.TEXTURE_CUBE_MAP_POSITIVE_X,6),J[i.TEXTURE_2D_ARRAY]=q(i.TEXTURE_2D_ARRAY,i.TEXTURE_2D_ARRAY,1,1),J[i.TEXTURE_3D]=q(i.TEXTURE_3D,i.TEXTURE_3D,1,1),o.setClear(0,0,0,1),a.setClear(1),r.setClear(0),j(i.DEPTH_TEST),a.setFunc(3),_t(!1),Mt(1),j(i.CULL_FACE),V(0);function j(Z){u[Z]!==!0&&(i.enable(Z),u[Z]=!0)}function rt(Z){u[Z]!==!1&&(i.disable(Z),u[Z]=!1)}function ft(Z,At){return d[Z]!==At?(i.bindFramebuffer(Z,At),d[Z]=At,Z===i.DRAW_FRAMEBUFFER&&(d[i.FRAMEBUFFER]=At),Z===i.FRAMEBUFFER&&(d[i.DRAW_FRAMEBUFFER]=At),!0):!1}function vt(Z,At){let ot=h,mt=!1;if(Z){ot=f.get(At),ot===void 0&&(ot=[],f.set(At,ot));const Ut=Z.textures;if(ot.length!==Ut.length||ot[0]!==i.COLOR_ATTACHMENT0){for(let Dt=0,Jt=Ut.length;Dt<Jt;Dt++)ot[Dt]=i.COLOR_ATTACHMENT0+Dt;ot.length=Ut.length,mt=!0}}else ot[0]!==i.BACK&&(ot[0]=i.BACK,mt=!0);mt&&i.drawBuffers(ot)}function dt(Z){return p!==Z?(i.useProgram(Z),p=Z,!0):!1}const lt={100:i.FUNC_ADD,101:i.FUNC_SUBTRACT,102:i.FUNC_REVERSE_SUBTRACT};lt[103]=i.MIN,lt[104]=i.MAX;const gt={200:i.ZERO,201:i.ONE,202:i.SRC_COLOR,204:i.SRC_ALPHA,210:i.SRC_ALPHA_SATURATE,208:i.DST_COLOR,206:i.DST_ALPHA,203:i.ONE_MINUS_SRC_COLOR,205:i.ONE_MINUS_SRC_ALPHA,209:i.ONE_MINUS_DST_COLOR,207:i.ONE_MINUS_DST_ALPHA,211:i.CONSTANT_COLOR,212:i.ONE_MINUS_CONSTANT_COLOR,213:i.CONSTANT_ALPHA,214:i.ONE_MINUS_CONSTANT_ALPHA};function V(Z,At,ot,mt,Ut,Dt,Jt,Kt,Yt,Vt){if(Z===0){_===!0&&(rt(i.BLEND),_=!1);return}if(_===!1&&(j(i.BLEND),_=!0),Z!==5){if(Z!==m||Vt!==T){if((g!==100||M!==100)&&(i.blendEquation(i.FUNC_ADD),g=100,M=100),Vt)switch(Z){case 1:i.blendFuncSeparate(i.ONE,i.ONE_MINUS_SRC_ALPHA,i.ONE,i.ONE_MINUS_SRC_ALPHA);break;case 2:i.blendFunc(i.ONE,i.ONE);break;case 3:i.blendFuncSeparate(i.ZERO,i.ONE_MINUS_SRC_COLOR,i.ZERO,i.ONE);break;case 4:i.blendFuncSeparate(i.ZERO,i.SRC_COLOR,i.ZERO,i.SRC_ALPHA);break;default:console.error("THREE.WebGLState: Invalid blending: ",Z);break}else switch(Z){case 1:i.blendFuncSeparate(i.SRC_ALPHA,i.ONE_MINUS_SRC_ALPHA,i.ONE,i.ONE_MINUS_SRC_ALPHA);break;case 2:i.blendFunc(i.SRC_ALPHA,i.ONE);break;case 3:i.blendFuncSeparate(i.ZERO,i.ONE_MINUS_SRC_COLOR,i.ZERO,i.ONE);break;case 4:i.blendFunc(i.ZERO,i.SRC_COLOR);break;default:console.error("THREE.WebGLState: Invalid blending: ",Z);break}S=null,x=null,I=null,P=null,U.set(0,0,0),w=0,m=Z,T=Vt}return}Ut=Ut||At,Dt=Dt||ot,Jt=Jt||mt,(At!==g||Ut!==M)&&(i.blendEquationSeparate(lt[At],lt[Ut]),g=At,M=Ut),(ot!==S||mt!==x||Dt!==I||Jt!==P)&&(i.blendFuncSeparate(gt[ot],gt[mt],gt[Dt],gt[Jt]),S=ot,x=mt,I=Dt,P=Jt),(Kt.equals(U)===!1||Yt!==w)&&(i.blendColor(Kt.r,Kt.g,Kt.b,Yt),U.copy(Kt),w=Yt),m=Z,T=!1}function Ct(Z,At){Z.side===2?rt(i.CULL_FACE):j(i.CULL_FACE);let ot=Z.side===1;At&&(ot=!ot),_t(ot),Z.blending===1&&Z.transparent===!1?V(0):V(Z.blending,Z.blendEquation,Z.blendSrc,Z.blendDst,Z.blendEquationAlpha,Z.blendSrcAlpha,Z.blendDstAlpha,Z.blendColor,Z.blendAlpha,Z.premultipliedAlpha),a.setFunc(Z.depthFunc),a.setTest(Z.depthTest),a.setMask(Z.depthWrite),o.setMask(Z.colorWrite);const mt=Z.stencilWrite;r.setTest(mt),mt&&(r.setMask(Z.stencilWriteMask),r.setFunc(Z.stencilFunc,Z.stencilRef,Z.stencilFuncMask),r.setOp(Z.stencilFail,Z.stencilZFail,Z.stencilZPass)),Gt(Z.polygonOffset,Z.polygonOffsetFactor,Z.polygonOffsetUnits),Z.alphaToCoverage===!0?j(i.SAMPLE_ALPHA_TO_COVERAGE):rt(i.SAMPLE_ALPHA_TO_COVERAGE)}function _t(Z){A!==Z&&(Z?i.frontFace(i.CW):i.frontFace(i.CCW),A=Z)}function Mt(Z){Z!==0?(j(i.CULL_FACE),Z!==b&&(Z===1?i.cullFace(i.BACK):Z===2?i.cullFace(i.FRONT):i.cullFace(i.FRONT_AND_BACK))):rt(i.CULL_FACE),b=Z}function xt(Z){Z!==E&&(G&&i.lineWidth(Z),E=Z)}function Gt(Z,At,ot){Z?(j(i.POLYGON_OFFSET_FILL),(y!==At||v!==ot)&&(i.polygonOffset(At,ot),y=At,v=ot)):rt(i.POLYGON_OFFSET_FILL)}function Rt(Z){Z?j(i.SCISSOR_TEST):rt(i.SCISSOR_TEST)}function W(Z){Z===void 0&&(Z=i.TEXTURE0+C-1),L!==Z&&(i.activeTexture(Z),L=Z)}function B(Z,At,ot){ot===void 0&&(L===null?ot=i.TEXTURE0+C-1:ot=L);let mt=F[ot];mt===void 0&&(mt={type:void 0,texture:void 0},F[ot]=mt),(mt.type!==Z||mt.texture!==At)&&(L!==ot&&(i.activeTexture(ot),L=ot),i.bindTexture(Z,At||J[Z]),mt.type=Z,mt.texture=At)}function nt(){const Z=F[L];Z!==void 0&&Z.type!==void 0&&(i.bindTexture(Z.type,null),Z.type=void 0,Z.texture=void 0)}function Q(){try{i.compressedTexImage2D.apply(i,arguments)}catch(Z){console.error("THREE.WebGLState:",Z)}}function tt(){try{i.compressedTexImage3D.apply(i,arguments)}catch(Z){console.error("THREE.WebGLState:",Z)}}function $(){try{i.texSubImage2D.apply(i,arguments)}catch(Z){console.error("THREE.WebGLState:",Z)}}function pt(){try{i.texSubImage3D.apply(i,arguments)}catch(Z){console.error("THREE.WebGLState:",Z)}}function ut(){try{i.compressedTexSubImage2D.apply(i,arguments)}catch(Z){console.error("THREE.WebGLState:",Z)}}function ht(){try{i.compressedTexSubImage3D.apply(i,arguments)}catch(Z){console.error("THREE.WebGLState:",Z)}}function Tt(){try{i.texStorage2D.apply(i,arguments)}catch(Z){console.error("THREE.WebGLState:",Z)}}function K(){try{i.texStorage3D.apply(i,arguments)}catch(Z){console.error("THREE.WebGLState:",Z)}}function st(){try{i.texImage2D.apply(i,arguments)}catch(Z){console.error("THREE.WebGLState:",Z)}}function St(){try{i.texImage3D.apply(i,arguments)}catch(Z){console.error("THREE.WebGLState:",Z)}}function Ot(Z){k.equals(Z)===!1&&(i.scissor(Z.x,Z.y,Z.z,Z.w),k.copy(Z))}function yt(Z){z.equals(Z)===!1&&(i.viewport(Z.x,Z.y,Z.z,Z.w),z.copy(Z))}function Zt(Z,At){let ot=l.get(At);ot===void 0&&(ot=new WeakMap,l.set(At,ot));let mt=ot.get(Z);mt===void 0&&(mt=i.getUniformBlockIndex(At,Z.name),ot.set(Z,mt))}function Lt(Z,At){const mt=l.get(At).get(Z);c.get(At)!==mt&&(i.uniformBlockBinding(At,mt,Z.__bindingPointIndex),c.set(At,mt))}function jt(){i.disable(i.BLEND),i.disable(i.CULL_FACE),i.disable(i.DEPTH_TEST),i.disable(i.POLYGON_OFFSET_FILL),i.disable(i.SCISSOR_TEST),i.disable(i.STENCIL_TEST),i.disable(i.SAMPLE_ALPHA_TO_COVERAGE),i.blendEquation(i.FUNC_ADD),i.blendFunc(i.ONE,i.ZERO),i.blendFuncSeparate(i.ONE,i.ZERO,i.ONE,i.ZERO),i.blendColor(0,0,0,0),i.colorMask(!0,!0,!0,!0),i.clearColor(0,0,0,0),i.depthMask(!0),i.depthFunc(i.LESS),a.setReversed(!1),i.clearDepth(1),i.stencilMask(4294967295),i.stencilFunc(i.ALWAYS,0,4294967295),i.stencilOp(i.KEEP,i.KEEP,i.KEEP),i.clearStencil(0),i.cullFace(i.BACK),i.frontFace(i.CCW),i.polygonOffset(0,0),i.activeTexture(i.TEXTURE0),i.bindFramebuffer(i.FRAMEBUFFER,null),i.bindFramebuffer(i.DRAW_FRAMEBUFFER,null),i.bindFramebuffer(i.READ_FRAMEBUFFER,null),i.useProgram(null),i.lineWidth(1),i.scissor(0,0,i.canvas.width,i.canvas.height),i.viewport(0,0,i.canvas.width,i.canvas.height),u={},L=null,F={},d={},f=new WeakMap,h=[],p=null,_=!1,m=null,g=null,S=null,x=null,M=null,I=null,P=null,U=new zt(0,0,0),w=0,T=!1,A=null,b=null,E=null,y=null,v=null,k.set(0,0,i.canvas.width,i.canvas.height),z.set(0,0,i.canvas.width,i.canvas.height),o.reset(),a.reset(),r.reset()}return{buffers:{color:o,depth:a,stencil:r},enable:j,disable:rt,bindFramebuffer:ft,drawBuffers:vt,useProgram:dt,setBlending:V,setMaterial:Ct,setFlipSided:_t,setCullFace:Mt,setLineWidth:xt,setPolygonOffset:Gt,setScissorTest:Rt,activeTexture:W,bindTexture:B,unbindTexture:nt,compressedTexImage2D:Q,compressedTexImage3D:tt,texImage2D:st,texImage3D:St,updateUBOMapping:Zt,uniformBlockBinding:Lt,texStorage2D:Tt,texStorage3D:K,texSubImage2D:$,texSubImage3D:pt,compressedTexSubImage2D:ut,compressedTexSubImage3D:ht,scissor:Ot,viewport:yt,reset:jt}}function D_(i,t,e,n,s,o,a){const r=t.has("WEBGL_multisampled_render_to_texture")?t.get("WEBGL_multisampled_render_to_texture"):null,c=typeof navigator>"u"?!1:/OculusBrowser/g.test(navigator.userAgent),l=new bt,u=new WeakMap;let d;const f=new WeakMap;let h=!1;try{h=typeof OffscreenCanvas<"u"&&new OffscreenCanvas(1,1).getContext("2d")!==null}catch{}function p(W,B){return h?new OffscreenCanvas(W,B):yc("canvas")}function _(W,B,nt){let Q=1;const tt=Rt(W);if((tt.width>nt||tt.height>nt)&&(Q=nt/Math.max(tt.width,tt.height)),Q<1)if(typeof HTMLImageElement<"u"&&W instanceof HTMLImageElement||typeof HTMLCanvasElement<"u"&&W instanceof HTMLCanvasElement||typeof ImageBitmap<"u"&&W instanceof ImageBitmap||typeof VideoFrame<"u"&&W instanceof VideoFrame){const $=Math.floor(Q*tt.width),pt=Math.floor(Q*tt.height);d===void 0&&(d=p($,pt));const ut=B?p($,pt):d;return ut.width=$,ut.height=pt,ut.getContext("2d").drawImage(W,0,0,$,pt),console.warn("THREE.WebGLRenderer: Texture has been resized from ("+tt.width+"x"+tt.height+") to ("+$+"x"+pt+")."),ut}else return"data"in W&&console.warn("THREE.WebGLRenderer: Image in DataTexture is too big ("+tt.width+"x"+tt.height+")."),W;return W}function m(W){return W.generateMipmaps}function g(W){i.generateMipmap(W)}function S(W){return W.isWebGLCubeRenderTarget?i.TEXTURE_CUBE_MAP:W.isWebGL3DRenderTarget?i.TEXTURE_3D:W.isWebGLArrayRenderTarget||W.isCompressedArrayTexture?i.TEXTURE_2D_ARRAY:i.TEXTURE_2D}function x(W,B,nt,Q,tt=!1){if(W!==null){if(i[W]!==void 0)return i[W];console.warn("THREE.WebGLRenderer: Attempt to use non-existing WebGL internal format '"+W+"'")}let $=B;if(B===i.RED&&(nt===i.FLOAT&&($=i.R32F),nt===i.HALF_FLOAT&&($=i.R16F),nt===i.UNSIGNED_BYTE&&($=i.R8)),B===i.RED_INTEGER&&(nt===i.UNSIGNED_BYTE&&($=i.R8UI),nt===i.UNSIGNED_SHORT&&($=i.R16UI),nt===i.UNSIGNED_INT&&($=i.R32UI),nt===i.BYTE&&($=i.R8I),nt===i.SHORT&&($=i.R16I),nt===i.INT&&($=i.R32I)),B===i.RG&&(nt===i.FLOAT&&($=i.RG32F),nt===i.HALF_FLOAT&&($=i.RG16F),nt===i.UNSIGNED_BYTE&&($=i.RG8)),B===i.RG_INTEGER&&(nt===i.UNSIGNED_BYTE&&($=i.RG8UI),nt===i.UNSIGNED_SHORT&&($=i.RG16UI),nt===i.UNSIGNED_INT&&($=i.RG32UI),nt===i.BYTE&&($=i.RG8I),nt===i.SHORT&&($=i.RG16I),nt===i.INT&&($=i.RG32I)),B===i.RGB_INTEGER&&(nt===i.UNSIGNED_BYTE&&($=i.RGB8UI),nt===i.UNSIGNED_SHORT&&($=i.RGB16UI),nt===i.UNSIGNED_INT&&($=i.RGB32UI),nt===i.BYTE&&($=i.RGB8I),nt===i.SHORT&&($=i.RGB16I),nt===i.INT&&($=i.RGB32I)),B===i.RGBA_INTEGER&&(nt===i.UNSIGNED_BYTE&&($=i.RGBA8UI),nt===i.UNSIGNED_SHORT&&($=i.RGBA16UI),nt===i.UNSIGNED_INT&&($=i.RGBA32UI),nt===i.BYTE&&($=i.RGBA8I),nt===i.SHORT&&($=i.RGBA16I),nt===i.INT&&($=i.RGBA32I)),B===i.RGB&&nt===i.UNSIGNED_INT_5_9_9_9_REV&&($=i.RGB9_E5),B===i.RGBA){const pt=tt?Sc:fe.getTransfer(Q);nt===i.FLOAT&&($=i.RGBA32F),nt===i.HALF_FLOAT&&($=i.RGBA16F),nt===i.UNSIGNED_BYTE&&($=pt===Ee?i.SRGB8_ALPHA8:i.RGBA8),nt===i.UNSIGNED_SHORT_4_4_4_4&&($=i.RGBA4),nt===i.UNSIGNED_SHORT_5_5_5_1&&($=i.RGB5_A1)}return($===i.R16F||$===i.R32F||$===i.RG16F||$===i.RG32F||$===i.RGBA16F||$===i.RGBA32F)&&t.get("EXT_color_buffer_float"),$}function M(W,B){let nt;return W?B===null||B===1014||B===1020?nt=i.DEPTH24_STENCIL8:B===1015?nt=i.DEPTH32F_STENCIL8:B===1012&&(nt=i.DEPTH24_STENCIL8,console.warn("DepthTexture: 16 bit depth attachment is not supported with stencil. Using 24-bit attachment.")):B===null||B===1014||B===1020?nt=i.DEPTH_COMPONENT24:B===1015?nt=i.DEPTH_COMPONENT32F:B===1012&&(nt=i.DEPTH_COMPONENT16),nt}function I(W,B){return m(W)===!0||W.isFramebufferTexture&&W.minFilter!==1003&&W.minFilter!==1006?Math.log2(Math.max(B.width,B.height))+1:W.mipmaps!==void 0&&W.mipmaps.length>0?W.mipmaps.length:W.isCompressedTexture&&Array.isArray(W.image)?B.mipmaps.length:1}function P(W){const B=W.target;B.removeEventListener("dispose",P),w(B),B.isVideoTexture&&u.delete(B)}function U(W){const B=W.target;B.removeEventListener("dispose",U),A(B)}function w(W){const B=n.get(W);if(B.__webglInit===void 0)return;const nt=W.source,Q=f.get(nt);if(Q){const tt=Q[B.__cacheKey];tt.usedTimes--,tt.usedTimes===0&&T(W),Object.keys(Q).length===0&&f.delete(nt)}n.remove(W)}function T(W){const B=n.get(W);i.deleteTexture(B.__webglTexture);const nt=W.source,Q=f.get(nt);delete Q[B.__cacheKey],a.memory.textures--}function A(W){const B=n.get(W);if(W.depthTexture&&(W.depthTexture.dispose(),n.remove(W.depthTexture)),W.isWebGLCubeRenderTarget)for(let Q=0;Q<6;Q++){if(Array.isArray(B.__webglFramebuffer[Q]))for(let tt=0;tt<B.__webglFramebuffer[Q].length;tt++)i.deleteFramebuffer(B.__webglFramebuffer[Q][tt]);else i.deleteFramebuffer(B.__webglFramebuffer[Q]);B.__webglDepthbuffer&&i.deleteRenderbuffer(B.__webglDepthbuffer[Q])}else{if(Array.isArray(B.__webglFramebuffer))for(let Q=0;Q<B.__webglFramebuffer.length;Q++)i.deleteFramebuffer(B.__webglFramebuffer[Q]);else i.deleteFramebuffer(B.__webglFramebuffer);if(B.__webglDepthbuffer&&i.deleteRenderbuffer(B.__webglDepthbuffer),B.__webglMultisampledFramebuffer&&i.deleteFramebuffer(B.__webglMultisampledFramebuffer),B.__webglColorRenderbuffer)for(let Q=0;Q<B.__webglColorRenderbuffer.length;Q++)B.__webglColorRenderbuffer[Q]&&i.deleteRenderbuffer(B.__webglColorRenderbuffer[Q]);B.__webglDepthRenderbuffer&&i.deleteRenderbuffer(B.__webglDepthRenderbuffer)}const nt=W.textures;for(let Q=0,tt=nt.length;Q<tt;Q++){const $=n.get(nt[Q]);$.__webglTexture&&(i.deleteTexture($.__webglTexture),a.memory.textures--),n.remove(nt[Q])}n.remove(W)}let b=0;function E(){b=0}function y(){const W=b;return W>=s.maxTextures&&console.warn("THREE.WebGLTextures: Trying to use "+W+" texture units while this GPU supports only "+s.maxTextures),b+=1,W}function v(W){const B=[];return B.push(W.wrapS),B.push(W.wrapT),B.push(W.wrapR||0),B.push(W.magFilter),B.push(W.minFilter),B.push(W.anisotropy),B.push(W.internalFormat),B.push(W.format),B.push(W.type),B.push(W.generateMipmaps),B.push(W.premultiplyAlpha),B.push(W.flipY),B.push(W.unpackAlignment),B.push(W.colorSpace),B.join()}function C(W,B){const nt=n.get(W);if(W.isVideoTexture&&xt(W),W.isRenderTargetTexture===!1&&W.version>0&&nt.__version!==W.version){const Q=W.image;if(Q===null)console.warn("THREE.WebGLRenderer: Texture marked for update but no image data found.");else if(Q.complete===!1)console.warn("THREE.WebGLRenderer: Texture marked for update but image is incomplete");else{z(nt,W,B);return}}e.bindTexture(i.TEXTURE_2D,nt.__webglTexture,i.TEXTURE0+B)}function G(W,B){const nt=n.get(W);if(W.version>0&&nt.__version!==W.version){z(nt,W,B);return}e.bindTexture(i.TEXTURE_2D_ARRAY,nt.__webglTexture,i.TEXTURE0+B)}function N(W,B){const nt=n.get(W);if(W.version>0&&nt.__version!==W.version){z(nt,W,B);return}e.bindTexture(i.TEXTURE_3D,nt.__webglTexture,i.TEXTURE0+B)}function R(W,B){const nt=n.get(W);if(W.version>0&&nt.__version!==W.version){q(nt,W,B);return}e.bindTexture(i.TEXTURE_CUBE_MAP,nt.__webglTexture,i.TEXTURE0+B)}const L={1e3:i.REPEAT,1001:i.CLAMP_TO_EDGE,1002:i.MIRRORED_REPEAT},F={1003:i.NEAREST,1004:i.NEAREST_MIPMAP_NEAREST,1005:i.NEAREST_MIPMAP_LINEAR,1006:i.LINEAR,1007:i.LINEAR_MIPMAP_NEAREST,1008:i.LINEAR_MIPMAP_LINEAR},Y={512:i.NEVER,519:i.ALWAYS,513:i.LESS,515:i.LEQUAL,514:i.EQUAL,518:i.GEQUAL,516:i.GREATER,517:i.NOTEQUAL};function H(W,B){if(B.type===1015&&t.has("OES_texture_float_linear")===!1&&(B.magFilter===1006||B.magFilter===1007||B.magFilter===1005||B.magFilter===1008||B.minFilter===1006||B.minFilter===1007||B.minFilter===1005||B.minFilter===1008)&&console.warn("THREE.WebGLRenderer: Unable to use linear filtering with floating point textures. OES_texture_float_linear not supported on this device."),i.texParameteri(W,i.TEXTURE_WRAP_S,L[B.wrapS]),i.texParameteri(W,i.TEXTURE_WRAP_T,L[B.wrapT]),(W===i.TEXTURE_3D||W===i.TEXTURE_2D_ARRAY)&&i.texParameteri(W,i.TEXTURE_WRAP_R,L[B.wrapR]),i.texParameteri(W,i.TEXTURE_MAG_FILTER,F[B.magFilter]),i.texParameteri(W,i.TEXTURE_MIN_FILTER,F[B.minFilter]),B.compareFunction&&(i.texParameteri(W,i.TEXTURE_COMPARE_MODE,i.COMPARE_REF_TO_TEXTURE),i.texParameteri(W,i.TEXTURE_COMPARE_FUNC,Y[B.compareFunction])),t.has("EXT_texture_filter_anisotropic")===!0){if(B.magFilter===1003||B.minFilter!==1005&&B.minFilter!==1008||B.type===1015&&t.has("OES_texture_float_linear")===!1)return;if(B.anisotropy>1||n.get(B).__currentAnisotropy){const nt=t.get("EXT_texture_filter_anisotropic");i.texParameterf(W,nt.TEXTURE_MAX_ANISOTROPY_EXT,Math.min(B.anisotropy,s.getMaxAnisotropy())),n.get(B).__currentAnisotropy=B.anisotropy}}}function k(W,B){let nt=!1;W.__webglInit===void 0&&(W.__webglInit=!0,B.addEventListener("dispose",P));const Q=B.source;let tt=f.get(Q);tt===void 0&&(tt={},f.set(Q,tt));const $=v(B);if($!==W.__cacheKey){tt[$]===void 0&&(tt[$]={texture:i.createTexture(),usedTimes:0},a.memory.textures++,nt=!0),tt[$].usedTimes++;const pt=tt[W.__cacheKey];pt!==void 0&&(tt[W.__cacheKey].usedTimes--,pt.usedTimes===0&&T(B)),W.__cacheKey=$,W.__webglTexture=tt[$].texture}return nt}function z(W,B,nt){let Q=i.TEXTURE_2D;(B.isDataArrayTexture||B.isCompressedArrayTexture)&&(Q=i.TEXTURE_2D_ARRAY),B.isData3DTexture&&(Q=i.TEXTURE_3D);const tt=k(W,B),$=B.source;e.bindTexture(Q,W.__webglTexture,i.TEXTURE0+nt);const pt=n.get($);if($.version!==pt.__version||tt===!0){e.activeTexture(i.TEXTURE0+nt);const ut=fe.getPrimaries(fe.workingColorSpace),ht=B.colorSpace===""?null:fe.getPrimaries(B.colorSpace),Tt=B.colorSpace===""||ut===ht?i.NONE:i.BROWSER_DEFAULT_WEBGL;i.pixelStorei(i.UNPACK_FLIP_Y_WEBGL,B.flipY),i.pixelStorei(i.UNPACK_PREMULTIPLY_ALPHA_WEBGL,B.premultiplyAlpha),i.pixelStorei(i.UNPACK_ALIGNMENT,B.unpackAlignment),i.pixelStorei(i.UNPACK_COLORSPACE_CONVERSION_WEBGL,Tt);let K=_(B.image,!1,s.maxTextureSize);K=Gt(B,K);const st=o.convert(B.format,B.colorSpace),St=o.convert(B.type);let Ot=x(B.internalFormat,st,St,B.colorSpace,B.isVideoTexture);H(Q,B);let yt;const Zt=B.mipmaps,Lt=B.isVideoTexture!==!0,jt=pt.__version===void 0||tt===!0,Z=$.dataReady,At=I(B,K);if(B.isDepthTexture)Ot=M(B.format===1027,B.type),jt&&(Lt?e.texStorage2D(i.TEXTURE_2D,1,Ot,K.width,K.height):e.texImage2D(i.TEXTURE_2D,0,Ot,K.width,K.height,0,st,St,null));else if(B.isDataTexture)if(Zt.length>0){Lt&&jt&&e.texStorage2D(i.TEXTURE_2D,At,Ot,Zt[0].width,Zt[0].height);for(let ot=0,mt=Zt.length;ot<mt;ot++)yt=Zt[ot],Lt?Z&&e.texSubImage2D(i.TEXTURE_2D,ot,0,0,yt.width,yt.height,st,St,yt.data):e.texImage2D(i.TEXTURE_2D,ot,Ot,yt.width,yt.height,0,st,St,yt.data);B.generateMipmaps=!1}else Lt?(jt&&e.texStorage2D(i.TEXTURE_2D,At,Ot,K.width,K.height),Z&&e.texSubImage2D(i.TEXTURE_2D,0,0,0,K.width,K.height,st,St,K.data)):e.texImage2D(i.TEXTURE_2D,0,Ot,K.width,K.height,0,st,St,K.data);else if(B.isCompressedTexture)if(B.isCompressedArrayTexture){Lt&&jt&&e.texStorage3D(i.TEXTURE_2D_ARRAY,At,Ot,Zt[0].width,Zt[0].height,K.depth);for(let ot=0,mt=Zt.length;ot<mt;ot++)if(yt=Zt[ot],B.format!==1023)if(st!==null)if(Lt){if(Z)if(B.layerUpdates.size>0){const Ut=Td(yt.width,yt.height,B.format,B.type);for(const Dt of B.layerUpdates){const Jt=yt.data.subarray(Dt*Ut/yt.data.BYTES_PER_ELEMENT,(Dt+1)*Ut/yt.data.BYTES_PER_ELEMENT);e.compressedTexSubImage3D(i.TEXTURE_2D_ARRAY,ot,0,0,Dt,yt.width,yt.height,1,st,Jt)}B.clearLayerUpdates()}else e.compressedTexSubImage3D(i.TEXTURE_2D_ARRAY,ot,0,0,0,yt.width,yt.height,K.depth,st,yt.data)}else e.compressedTexImage3D(i.TEXTURE_2D_ARRAY,ot,Ot,yt.width,yt.height,K.depth,0,yt.data,0,0);else console.warn("THREE.WebGLRenderer: Attempt to load unsupported compressed texture format in .uploadTexture()");else Lt?Z&&e.texSubImage3D(i.TEXTURE_2D_ARRAY,ot,0,0,0,yt.width,yt.height,K.depth,st,St,yt.data):e.texImage3D(i.TEXTURE_2D_ARRAY,ot,Ot,yt.width,yt.height,K.depth,0,st,St,yt.data)}else{Lt&&jt&&e.texStorage2D(i.TEXTURE_2D,At,Ot,Zt[0].width,Zt[0].height);for(let ot=0,mt=Zt.length;ot<mt;ot++)yt=Zt[ot],B.format!==1023?st!==null?Lt?Z&&e.compressedTexSubImage2D(i.TEXTURE_2D,ot,0,0,yt.width,yt.height,st,yt.data):e.compressedTexImage2D(i.TEXTURE_2D,ot,Ot,yt.width,yt.height,0,yt.data):console.warn("THREE.WebGLRenderer: Attempt to load unsupported compressed texture format in .uploadTexture()"):Lt?Z&&e.texSubImage2D(i.TEXTURE_2D,ot,0,0,yt.width,yt.height,st,St,yt.data):e.texImage2D(i.TEXTURE_2D,ot,Ot,yt.width,yt.height,0,st,St,yt.data)}else if(B.isDataArrayTexture)if(Lt){if(jt&&e.texStorage3D(i.TEXTURE_2D_ARRAY,At,Ot,K.width,K.height,K.depth),Z)if(B.layerUpdates.size>0){const ot=Td(K.width,K.height,B.format,B.type);for(const mt of B.layerUpdates){const Ut=K.data.subarray(mt*ot/K.data.BYTES_PER_ELEMENT,(mt+1)*ot/K.data.BYTES_PER_ELEMENT);e.texSubImage3D(i.TEXTURE_2D_ARRAY,0,0,0,mt,K.width,K.height,1,st,St,Ut)}B.clearLayerUpdates()}else e.texSubImage3D(i.TEXTURE_2D_ARRAY,0,0,0,0,K.width,K.height,K.depth,st,St,K.data)}else e.texImage3D(i.TEXTURE_2D_ARRAY,0,Ot,K.width,K.height,K.depth,0,st,St,K.data);else if(B.isData3DTexture)Lt?(jt&&e.texStorage3D(i.TEXTURE_3D,At,Ot,K.width,K.height,K.depth),Z&&e.texSubImage3D(i.TEXTURE_3D,0,0,0,0,K.width,K.height,K.depth,st,St,K.data)):e.texImage3D(i.TEXTURE_3D,0,Ot,K.width,K.height,K.depth,0,st,St,K.data);else if(B.isFramebufferTexture){if(jt)if(Lt)e.texStorage2D(i.TEXTURE_2D,At,Ot,K.width,K.height);else{let ot=K.width,mt=K.height;for(let Ut=0;Ut<At;Ut++)e.texImage2D(i.TEXTURE_2D,Ut,Ot,ot,mt,0,st,St,null),ot>>=1,mt>>=1}}else if(Zt.length>0){if(Lt&&jt){const ot=Rt(Zt[0]);e.texStorage2D(i.TEXTURE_2D,At,Ot,ot.width,ot.height)}for(let ot=0,mt=Zt.length;ot<mt;ot++)yt=Zt[ot],Lt?Z&&e.texSubImage2D(i.TEXTURE_2D,ot,0,0,st,St,yt):e.texImage2D(i.TEXTURE_2D,ot,Ot,st,St,yt);B.generateMipmaps=!1}else if(Lt){if(jt){const ot=Rt(K);e.texStorage2D(i.TEXTURE_2D,At,Ot,ot.width,ot.height)}Z&&e.texSubImage2D(i.TEXTURE_2D,0,0,0,st,St,K)}else e.texImage2D(i.TEXTURE_2D,0,Ot,st,St,K);m(B)&&g(Q),pt.__version=$.version,B.onUpdate&&B.onUpdate(B)}W.__version=B.version}function q(W,B,nt){if(B.image.length!==6)return;const Q=k(W,B),tt=B.source;e.bindTexture(i.TEXTURE_CUBE_MAP,W.__webglTexture,i.TEXTURE0+nt);const $=n.get(tt);if(tt.version!==$.__version||Q===!0){e.activeTexture(i.TEXTURE0+nt);const pt=fe.getPrimaries(fe.workingColorSpace),ut=B.colorSpace===""?null:fe.getPrimaries(B.colorSpace),ht=B.colorSpace===""||pt===ut?i.NONE:i.BROWSER_DEFAULT_WEBGL;i.pixelStorei(i.UNPACK_FLIP_Y_WEBGL,B.flipY),i.pixelStorei(i.UNPACK_PREMULTIPLY_ALPHA_WEBGL,B.premultiplyAlpha),i.pixelStorei(i.UNPACK_ALIGNMENT,B.unpackAlignment),i.pixelStorei(i.UNPACK_COLORSPACE_CONVERSION_WEBGL,ht);const Tt=B.isCompressedTexture||B.image[0].isCompressedTexture,K=B.image[0]&&B.image[0].isDataTexture,st=[];for(let mt=0;mt<6;mt++)!Tt&&!K?st[mt]=_(B.image[mt],!0,s.maxCubemapSize):st[mt]=K?B.image[mt].image:B.image[mt],st[mt]=Gt(B,st[mt]);const St=st[0],Ot=o.convert(B.format,B.colorSpace),yt=o.convert(B.type),Zt=x(B.internalFormat,Ot,yt,B.colorSpace),Lt=B.isVideoTexture!==!0,jt=$.__version===void 0||Q===!0,Z=tt.dataReady;let At=I(B,St);H(i.TEXTURE_CUBE_MAP,B);let ot;if(Tt){Lt&&jt&&e.texStorage2D(i.TEXTURE_CUBE_MAP,At,Zt,St.width,St.height);for(let mt=0;mt<6;mt++){ot=st[mt].mipmaps;for(let Ut=0;Ut<ot.length;Ut++){const Dt=ot[Ut];B.format!==1023?Ot!==null?Lt?Z&&e.compressedTexSubImage2D(i.TEXTURE_CUBE_MAP_POSITIVE_X+mt,Ut,0,0,Dt.width,Dt.height,Ot,Dt.data):e.compressedTexImage2D(i.TEXTURE_CUBE_MAP_POSITIVE_X+mt,Ut,Zt,Dt.width,Dt.height,0,Dt.data):console.warn("THREE.WebGLRenderer: Attempt to load unsupported compressed texture format in .setTextureCube()"):Lt?Z&&e.texSubImage2D(i.TEXTURE_CUBE_MAP_POSITIVE_X+mt,Ut,0,0,Dt.width,Dt.height,Ot,yt,Dt.data):e.texImage2D(i.TEXTURE_CUBE_MAP_POSITIVE_X+mt,Ut,Zt,Dt.width,Dt.height,0,Ot,yt,Dt.data)}}}else{if(ot=B.mipmaps,Lt&&jt){ot.length>0&&At++;const mt=Rt(st[0]);e.texStorage2D(i.TEXTURE_CUBE_MAP,At,Zt,mt.width,mt.height)}for(let mt=0;mt<6;mt++)if(K){Lt?Z&&e.texSubImage2D(i.TEXTURE_CUBE_MAP_POSITIVE_X+mt,0,0,0,st[mt].width,st[mt].height,Ot,yt,st[mt].data):e.texImage2D(i.TEXTURE_CUBE_MAP_POSITIVE_X+mt,0,Zt,st[mt].width,st[mt].height,0,Ot,yt,st[mt].data);for(let Ut=0;Ut<ot.length;Ut++){const Jt=ot[Ut].image[mt].image;Lt?Z&&e.texSubImage2D(i.TEXTURE_CUBE_MAP_POSITIVE_X+mt,Ut+1,0,0,Jt.width,Jt.height,Ot,yt,Jt.data):e.texImage2D(i.TEXTURE_CUBE_MAP_POSITIVE_X+mt,Ut+1,Zt,Jt.width,Jt.height,0,Ot,yt,Jt.data)}}else{Lt?Z&&e.texSubImage2D(i.TEXTURE_CUBE_MAP_POSITIVE_X+mt,0,0,0,Ot,yt,st[mt]):e.texImage2D(i.TEXTURE_CUBE_MAP_POSITIVE_X+mt,0,Zt,Ot,yt,st[mt]);for(let Ut=0;Ut<ot.length;Ut++){const Dt=ot[Ut];Lt?Z&&e.texSubImage2D(i.TEXTURE_CUBE_MAP_POSITIVE_X+mt,Ut+1,0,0,Ot,yt,Dt.image[mt]):e.texImage2D(i.TEXTURE_CUBE_MAP_POSITIVE_X+mt,Ut+1,Zt,Ot,yt,Dt.image[mt])}}}m(B)&&g(i.TEXTURE_CUBE_MAP),$.__version=tt.version,B.onUpdate&&B.onUpdate(B)}W.__version=B.version}function J(W,B,nt,Q,tt,$){const pt=o.convert(nt.format,nt.colorSpace),ut=o.convert(nt.type),ht=x(nt.internalFormat,pt,ut,nt.colorSpace),Tt=n.get(B),K=n.get(nt);if(K.__renderTarget=B,!Tt.__hasExternalTextures){const st=Math.max(1,B.width>>$),St=Math.max(1,B.height>>$);tt===i.TEXTURE_3D||tt===i.TEXTURE_2D_ARRAY?e.texImage3D(tt,$,ht,st,St,B.depth,0,pt,ut,null):e.texImage2D(tt,$,ht,st,St,0,pt,ut,null)}e.bindFramebuffer(i.FRAMEBUFFER,W),Mt(B)?r.framebufferTexture2DMultisampleEXT(i.FRAMEBUFFER,Q,tt,K.__webglTexture,0,_t(B)):(tt===i.TEXTURE_2D||tt>=i.TEXTURE_CUBE_MAP_POSITIVE_X&&tt<=i.TEXTURE_CUBE_MAP_NEGATIVE_Z)&&i.framebufferTexture2D(i.FRAMEBUFFER,Q,tt,K.__webglTexture,$),e.bindFramebuffer(i.FRAMEBUFFER,null)}function j(W,B,nt){if(i.bindRenderbuffer(i.RENDERBUFFER,W),B.depthBuffer){const Q=B.depthTexture,tt=Q&&Q.isDepthTexture?Q.type:null,$=M(B.stencilBuffer,tt),pt=B.stencilBuffer?i.DEPTH_STENCIL_ATTACHMENT:i.DEPTH_ATTACHMENT,ut=_t(B);Mt(B)?r.renderbufferStorageMultisampleEXT(i.RENDERBUFFER,ut,$,B.width,B.height):nt?i.renderbufferStorageMultisample(i.RENDERBUFFER,ut,$,B.width,B.height):i.renderbufferStorage(i.RENDERBUFFER,$,B.width,B.height),i.framebufferRenderbuffer(i.FRAMEBUFFER,pt,i.RENDERBUFFER,W)}else{const Q=B.textures;for(let tt=0;tt<Q.length;tt++){const $=Q[tt],pt=o.convert($.format,$.colorSpace),ut=o.convert($.type),ht=x($.internalFormat,pt,ut,$.colorSpace),Tt=_t(B);nt&&Mt(B)===!1?i.renderbufferStorageMultisample(i.RENDERBUFFER,Tt,ht,B.width,B.height):Mt(B)?r.renderbufferStorageMultisampleEXT(i.RENDERBUFFER,Tt,ht,B.width,B.height):i.renderbufferStorage(i.RENDERBUFFER,ht,B.width,B.height)}}i.bindRenderbuffer(i.RENDERBUFFER,null)}function rt(W,B){if(B&&B.isWebGLCubeRenderTarget)throw new Error("Depth Texture with cube render targets is not supported");if(e.bindFramebuffer(i.FRAMEBUFFER,W),!(B.depthTexture&&B.depthTexture.isDepthTexture))throw new Error("renderTarget.depthTexture must be an instance of THREE.DepthTexture");const Q=n.get(B.depthTexture);Q.__renderTarget=B,(!Q.__webglTexture||B.depthTexture.image.width!==B.width||B.depthTexture.image.height!==B.height)&&(B.depthTexture.image.width=B.width,B.depthTexture.image.height=B.height,B.depthTexture.needsUpdate=!0),C(B.depthTexture,0);const tt=Q.__webglTexture,$=_t(B);if(B.depthTexture.format===1026)Mt(B)?r.framebufferTexture2DMultisampleEXT(i.FRAMEBUFFER,i.DEPTH_ATTACHMENT,i.TEXTURE_2D,tt,0,$):i.framebufferTexture2D(i.FRAMEBUFFER,i.DEPTH_ATTACHMENT,i.TEXTURE_2D,tt,0);else if(B.depthTexture.format===1027)Mt(B)?r.framebufferTexture2DMultisampleEXT(i.FRAMEBUFFER,i.DEPTH_STENCIL_ATTACHMENT,i.TEXTURE_2D,tt,0,$):i.framebufferTexture2D(i.FRAMEBUFFER,i.DEPTH_STENCIL_ATTACHMENT,i.TEXTURE_2D,tt,0);else throw new Error("Unknown depthTexture format")}function ft(W){const B=n.get(W),nt=W.isWebGLCubeRenderTarget===!0;if(B.__boundDepthTexture!==W.depthTexture){const Q=W.depthTexture;if(B.__depthDisposeCallback&&B.__depthDisposeCallback(),Q){const tt=()=>{delete B.__boundDepthTexture,delete B.__depthDisposeCallback,Q.removeEventListener("dispose",tt)};Q.addEventListener("dispose",tt),B.__depthDisposeCallback=tt}B.__boundDepthTexture=Q}if(W.depthTexture&&!B.__autoAllocateDepthBuffer){if(nt)throw new Error("target.depthTexture not supported in Cube render targets");rt(B.__webglFramebuffer,W)}else if(nt){B.__webglDepthbuffer=[];for(let Q=0;Q<6;Q++)if(e.bindFramebuffer(i.FRAMEBUFFER,B.__webglFramebuffer[Q]),B.__webglDepthbuffer[Q]===void 0)B.__webglDepthbuffer[Q]=i.createRenderbuffer(),j(B.__webglDepthbuffer[Q],W,!1);else{const tt=W.stencilBuffer?i.DEPTH_STENCIL_ATTACHMENT:i.DEPTH_ATTACHMENT,$=B.__webglDepthbuffer[Q];i.bindRenderbuffer(i.RENDERBUFFER,$),i.framebufferRenderbuffer(i.FRAMEBUFFER,tt,i.RENDERBUFFER,$)}}else if(e.bindFramebuffer(i.FRAMEBUFFER,B.__webglFramebuffer),B.__webglDepthbuffer===void 0)B.__webglDepthbuffer=i.createRenderbuffer(),j(B.__webglDepthbuffer,W,!1);else{const Q=W.stencilBuffer?i.DEPTH_STENCIL_ATTACHMENT:i.DEPTH_ATTACHMENT,tt=B.__webglDepthbuffer;i.bindRenderbuffer(i.RENDERBUFFER,tt),i.framebufferRenderbuffer(i.FRAMEBUFFER,Q,i.RENDERBUFFER,tt)}e.bindFramebuffer(i.FRAMEBUFFER,null)}function vt(W,B,nt){const Q=n.get(W);B!==void 0&&J(Q.__webglFramebuffer,W,W.texture,i.COLOR_ATTACHMENT0,i.TEXTURE_2D,0),nt!==void 0&&ft(W)}function dt(W){const B=W.texture,nt=n.get(W),Q=n.get(B);W.addEventListener("dispose",U);const tt=W.textures,$=W.isWebGLCubeRenderTarget===!0,pt=tt.length>1;if(pt||(Q.__webglTexture===void 0&&(Q.__webglTexture=i.createTexture()),Q.__version=B.version,a.memory.textures++),$){nt.__webglFramebuffer=[];for(let ut=0;ut<6;ut++)if(B.mipmaps&&B.mipmaps.length>0){nt.__webglFramebuffer[ut]=[];for(let ht=0;ht<B.mipmaps.length;ht++)nt.__webglFramebuffer[ut][ht]=i.createFramebuffer()}else nt.__webglFramebuffer[ut]=i.createFramebuffer()}else{if(B.mipmaps&&B.mipmaps.length>0){nt.__webglFramebuffer=[];for(let ut=0;ut<B.mipmaps.length;ut++)nt.__webglFramebuffer[ut]=i.createFramebuffer()}else nt.__webglFramebuffer=i.createFramebuffer();if(pt)for(let ut=0,ht=tt.length;ut<ht;ut++){const Tt=n.get(tt[ut]);Tt.__webglTexture===void 0&&(Tt.__webglTexture=i.createTexture(),a.memory.textures++)}if(W.samples>0&&Mt(W)===!1){nt.__webglMultisampledFramebuffer=i.createFramebuffer(),nt.__webglColorRenderbuffer=[],e.bindFramebuffer(i.FRAMEBUFFER,nt.__webglMultisampledFramebuffer);for(let ut=0;ut<tt.length;ut++){const ht=tt[ut];nt.__webglColorRenderbuffer[ut]=i.createRenderbuffer(),i.bindRenderbuffer(i.RENDERBUFFER,nt.__webglColorRenderbuffer[ut]);const Tt=o.convert(ht.format,ht.colorSpace),K=o.convert(ht.type),st=x(ht.internalFormat,Tt,K,ht.colorSpace,W.isXRRenderTarget===!0),St=_t(W);i.renderbufferStorageMultisample(i.RENDERBUFFER,St,st,W.width,W.height),i.framebufferRenderbuffer(i.FRAMEBUFFER,i.COLOR_ATTACHMENT0+ut,i.RENDERBUFFER,nt.__webglColorRenderbuffer[ut])}i.bindRenderbuffer(i.RENDERBUFFER,null),W.depthBuffer&&(nt.__webglDepthRenderbuffer=i.createRenderbuffer(),j(nt.__webglDepthRenderbuffer,W,!0)),e.bindFramebuffer(i.FRAMEBUFFER,null)}}if($){e.bindTexture(i.TEXTURE_CUBE_MAP,Q.__webglTexture),H(i.TEXTURE_CUBE_MAP,B);for(let ut=0;ut<6;ut++)if(B.mipmaps&&B.mipmaps.length>0)for(let ht=0;ht<B.mipmaps.length;ht++)J(nt.__webglFramebuffer[ut][ht],W,B,i.COLOR_ATTACHMENT0,i.TEXTURE_CUBE_MAP_POSITIVE_X+ut,ht);else J(nt.__webglFramebuffer[ut],W,B,i.COLOR_ATTACHMENT0,i.TEXTURE_CUBE_MAP_POSITIVE_X+ut,0);m(B)&&g(i.TEXTURE_CUBE_MAP),e.unbindTexture()}else if(pt){for(let ut=0,ht=tt.length;ut<ht;ut++){const Tt=tt[ut],K=n.get(Tt);e.bindTexture(i.TEXTURE_2D,K.__webglTexture),H(i.TEXTURE_2D,Tt),J(nt.__webglFramebuffer,W,Tt,i.COLOR_ATTACHMENT0+ut,i.TEXTURE_2D,0),m(Tt)&&g(i.TEXTURE_2D)}e.unbindTexture()}else{let ut=i.TEXTURE_2D;if((W.isWebGL3DRenderTarget||W.isWebGLArrayRenderTarget)&&(ut=W.isWebGL3DRenderTarget?i.TEXTURE_3D:i.TEXTURE_2D_ARRAY),e.bindTexture(ut,Q.__webglTexture),H(ut,B),B.mipmaps&&B.mipmaps.length>0)for(let ht=0;ht<B.mipmaps.length;ht++)J(nt.__webglFramebuffer[ht],W,B,i.COLOR_ATTACHMENT0,ut,ht);else J(nt.__webglFramebuffer,W,B,i.COLOR_ATTACHMENT0,ut,0);m(B)&&g(ut),e.unbindTexture()}W.depthBuffer&&ft(W)}function lt(W){const B=W.textures;for(let nt=0,Q=B.length;nt<Q;nt++){const tt=B[nt];if(m(tt)){const $=S(W),pt=n.get(tt).__webglTexture;e.bindTexture($,pt),g($),e.unbindTexture()}}}const gt=[],V=[];function Ct(W){if(W.samples>0){if(Mt(W)===!1){const B=W.textures,nt=W.width,Q=W.height;let tt=i.COLOR_BUFFER_BIT;const $=W.stencilBuffer?i.DEPTH_STENCIL_ATTACHMENT:i.DEPTH_ATTACHMENT,pt=n.get(W),ut=B.length>1;if(ut)for(let ht=0;ht<B.length;ht++)e.bindFramebuffer(i.FRAMEBUFFER,pt.__webglMultisampledFramebuffer),i.framebufferRenderbuffer(i.FRAMEBUFFER,i.COLOR_ATTACHMENT0+ht,i.RENDERBUFFER,null),e.bindFramebuffer(i.FRAMEBUFFER,pt.__webglFramebuffer),i.framebufferTexture2D(i.DRAW_FRAMEBUFFER,i.COLOR_ATTACHMENT0+ht,i.TEXTURE_2D,null,0);e.bindFramebuffer(i.READ_FRAMEBUFFER,pt.__webglMultisampledFramebuffer),e.bindFramebuffer(i.DRAW_FRAMEBUFFER,pt.__webglFramebuffer);for(let ht=0;ht<B.length;ht++){if(W.resolveDepthBuffer&&(W.depthBuffer&&(tt|=i.DEPTH_BUFFER_BIT),W.stencilBuffer&&W.resolveStencilBuffer&&(tt|=i.STENCIL_BUFFER_BIT)),ut){i.framebufferRenderbuffer(i.READ_FRAMEBUFFER,i.COLOR_ATTACHMENT0,i.RENDERBUFFER,pt.__webglColorRenderbuffer[ht]);const Tt=n.get(B[ht]).__webglTexture;i.framebufferTexture2D(i.DRAW_FRAMEBUFFER,i.COLOR_ATTACHMENT0,i.TEXTURE_2D,Tt,0)}i.blitFramebuffer(0,0,nt,Q,0,0,nt,Q,tt,i.NEAREST),c===!0&&(gt.length=0,V.length=0,gt.push(i.COLOR_ATTACHMENT0+ht),W.depthBuffer&&W.resolveDepthBuffer===!1&&(gt.push($),V.push($),i.invalidateFramebuffer(i.DRAW_FRAMEBUFFER,V)),i.invalidateFramebuffer(i.READ_FRAMEBUFFER,gt))}if(e.bindFramebuffer(i.READ_FRAMEBUFFER,null),e.bindFramebuffer(i.DRAW_FRAMEBUFFER,null),ut)for(let ht=0;ht<B.length;ht++){e.bindFramebuffer(i.FRAMEBUFFER,pt.__webglMultisampledFramebuffer),i.framebufferRenderbuffer(i.FRAMEBUFFER,i.COLOR_ATTACHMENT0+ht,i.RENDERBUFFER,pt.__webglColorRenderbuffer[ht]);const Tt=n.get(B[ht]).__webglTexture;e.bindFramebuffer(i.FRAMEBUFFER,pt.__webglFramebuffer),i.framebufferTexture2D(i.DRAW_FRAMEBUFFER,i.COLOR_ATTACHMENT0+ht,i.TEXTURE_2D,Tt,0)}e.bindFramebuffer(i.DRAW_FRAMEBUFFER,pt.__webglMultisampledFramebuffer)}else if(W.depthBuffer&&W.resolveDepthBuffer===!1&&c){const B=W.stencilBuffer?i.DEPTH_STENCIL_ATTACHMENT:i.DEPTH_ATTACHMENT;i.invalidateFramebuffer(i.DRAW_FRAMEBUFFER,[B])}}}function _t(W){return Math.min(s.maxSamples,W.samples)}function Mt(W){const B=n.get(W);return W.samples>0&&t.has("WEBGL_multisampled_render_to_texture")===!0&&B.__useRenderToTexture!==!1}function xt(W){const B=a.render.frame;u.get(W)!==B&&(u.set(W,B),W.update())}function Gt(W,B){const nt=W.colorSpace,Q=W.format,tt=W.type;return W.isCompressedTexture===!0||W.isVideoTexture===!0||nt!==ar&&nt!==""&&(fe.getTransfer(nt)===Ee?(Q!==1023||tt!==1009)&&console.warn("THREE.WebGLTextures: sRGB encoded textures have to use RGBAFormat and UnsignedByteType."):console.error("THREE.WebGLTextures: Unsupported texture color space:",nt)),B}function Rt(W){return typeof HTMLImageElement<"u"&&W instanceof HTMLImageElement?(l.width=W.naturalWidth||W.width,l.height=W.naturalHeight||W.height):typeof VideoFrame<"u"&&W instanceof VideoFrame?(l.width=W.displayWidth,l.height=W.displayHeight):(l.width=W.width,l.height=W.height),l}this.allocateTextureUnit=y,this.resetTextureUnits=E,this.setTexture2D=C,this.setTexture2DArray=G,this.setTexture3D=N,this.setTextureCube=R,this.rebindTextures=vt,this.setupRenderTarget=dt,this.updateRenderTargetMipmap=lt,this.updateMultisampleRenderTarget=Ct,this.setupDepthRenderbuffer=ft,this.setupFrameBufferTexture=J,this.useMultisampledRTT=Mt}function U_(i,t){function e(n,s=""){let o;const a=fe.getTransfer(s);if(n===1009)return i.UNSIGNED_BYTE;if(n===1017)return i.UNSIGNED_SHORT_4_4_4_4;if(n===1018)return i.UNSIGNED_SHORT_5_5_5_1;if(n===35902)return i.UNSIGNED_INT_5_9_9_9_REV;if(n===1010)return i.BYTE;if(n===1011)return i.SHORT;if(n===1012)return i.UNSIGNED_SHORT;if(n===1013)return i.INT;if(n===1014)return i.UNSIGNED_INT;if(n===1015)return i.FLOAT;if(n===1016)return i.HALF_FLOAT;if(n===1021)return i.ALPHA;if(n===1022)return i.RGB;if(n===1023)return i.RGBA;if(n===1024)return i.LUMINANCE;if(n===1025)return i.LUMINANCE_ALPHA;if(n===1026)return i.DEPTH_COMPONENT;if(n===1027)return i.DEPTH_STENCIL;if(n===1028)return i.RED;if(n===1029)return i.RED_INTEGER;if(n===1030)return i.RG;if(n===1031)return i.RG_INTEGER;if(n===1033)return i.RGBA_INTEGER;if(n===33776||n===33777||n===33778||n===33779)if(a===Ee)if(o=t.get("WEBGL_compressed_texture_s3tc_srgb"),o!==null){if(n===33776)return o.COMPRESSED_SRGB_S3TC_DXT1_EXT;if(n===33777)return o.COMPRESSED_SRGB_ALPHA_S3TC_DXT1_EXT;if(n===33778)return o.COMPRESSED_SRGB_ALPHA_S3TC_DXT3_EXT;if(n===33779)return o.COMPRESSED_SRGB_ALPHA_S3TC_DXT5_EXT}else return null;else if(o=t.get("WEBGL_compressed_texture_s3tc"),o!==null){if(n===33776)return o.COMPRESSED_RGB_S3TC_DXT1_EXT;if(n===33777)return o.COMPRESSED_RGBA_S3TC_DXT1_EXT;if(n===33778)return o.COMPRESSED_RGBA_S3TC_DXT3_EXT;if(n===33779)return o.COMPRESSED_RGBA_S3TC_DXT5_EXT}else return null;if(n===35840||n===35841||n===35842||n===35843)if(o=t.get("WEBGL_compressed_texture_pvrtc"),o!==null){if(n===35840)return o.COMPRESSED_RGB_PVRTC_4BPPV1_IMG;if(n===35841)return o.COMPRESSED_RGB_PVRTC_2BPPV1_IMG;if(n===35842)return o.COMPRESSED_RGBA_PVRTC_4BPPV1_IMG;if(n===35843)return o.COMPRESSED_RGBA_PVRTC_2BPPV1_IMG}else return null;if(n===36196||n===37492||n===37496)if(o=t.get("WEBGL_compressed_texture_etc"),o!==null){if(n===36196||n===37492)return a===Ee?o.COMPRESSED_SRGB8_ETC2:o.COMPRESSED_RGB8_ETC2;if(n===37496)return a===Ee?o.COMPRESSED_SRGB8_ALPHA8_ETC2_EAC:o.COMPRESSED_RGBA8_ETC2_EAC}else return null;if(n===37808||n===37809||n===37810||n===37811||n===37812||n===37813||n===37814||n===37815||n===37816||n===37817||n===37818||n===37819||n===37820||n===37821)if(o=t.get("WEBGL_compressed_texture_astc"),o!==null){if(n===37808)return a===Ee?o.COMPRESSED_SRGB8_ALPHA8_ASTC_4x4_KHR:o.COMPRESSED_RGBA_ASTC_4x4_KHR;if(n===37809)return a===Ee?o.COMPRESSED_SRGB8_ALPHA8_ASTC_5x4_KHR:o.COMPRESSED_RGBA_ASTC_5x4_KHR;if(n===37810)return a===Ee?o.COMPRESSED_SRGB8_ALPHA8_ASTC_5x5_KHR:o.COMPRESSED_RGBA_ASTC_5x5_KHR;if(n===37811)return a===Ee?o.COMPRESSED_SRGB8_ALPHA8_ASTC_6x5_KHR:o.COMPRESSED_RGBA_ASTC_6x5_KHR;if(n===37812)return a===Ee?o.COMPRESSED_SRGB8_ALPHA8_ASTC_6x6_KHR:o.COMPRESSED_RGBA_ASTC_6x6_KHR;if(n===37813)return a===Ee?o.COMPRESSED_SRGB8_ALPHA8_ASTC_8x5_KHR:o.COMPRESSED_RGBA_ASTC_8x5_KHR;if(n===37814)return a===Ee?o.COMPRESSED_SRGB8_ALPHA8_ASTC_8x6_KHR:o.COMPRESSED_RGBA_ASTC_8x6_KHR;if(n===37815)return a===Ee?o.COMPRESSED_SRGB8_ALPHA8_ASTC_8x8_KHR:o.COMPRESSED_RGBA_ASTC_8x8_KHR;if(n===37816)return a===Ee?o.COMPRESSED_SRGB8_ALPHA8_ASTC_10x5_KHR:o.COMPRESSED_RGBA_ASTC_10x5_KHR;if(n===37817)return a===Ee?o.COMPRESSED_SRGB8_ALPHA8_ASTC_10x6_KHR:o.COMPRESSED_RGBA_ASTC_10x6_KHR;if(n===37818)return a===Ee?o.COMPRESSED_SRGB8_ALPHA8_ASTC_10x8_KHR:o.COMPRESSED_RGBA_ASTC_10x8_KHR;if(n===37819)return a===Ee?o.COMPRESSED_SRGB8_ALPHA8_ASTC_10x10_KHR:o.COMPRESSED_RGBA_ASTC_10x10_KHR;if(n===37820)return a===Ee?o.COMPRESSED_SRGB8_ALPHA8_ASTC_12x10_KHR:o.COMPRESSED_RGBA_ASTC_12x10_KHR;if(n===37821)return a===Ee?o.COMPRESSED_SRGB8_ALPHA8_ASTC_12x12_KHR:o.COMPRESSED_RGBA_ASTC_12x12_KHR}else return null;if(n===36492||n===36494||n===36495)if(o=t.get("EXT_texture_compression_bptc"),o!==null){if(n===36492)return a===Ee?o.COMPRESSED_SRGB_ALPHA_BPTC_UNORM_EXT:o.COMPRESSED_RGBA_BPTC_UNORM_EXT;if(n===36494)return o.COMPRESSED_RGB_BPTC_SIGNED_FLOAT_EXT;if(n===36495)return o.COMPRESSED_RGB_BPTC_UNSIGNED_FLOAT_EXT}else return null;if(n===36283||n===36284||n===36285||n===36286)if(o=t.get("EXT_texture_compression_rgtc"),o!==null){if(n===36492)return o.COMPRESSED_RED_RGTC1_EXT;if(n===36284)return o.COMPRESSED_SIGNED_RED_RGTC1_EXT;if(n===36285)return o.COMPRESSED_RED_GREEN_RGTC2_EXT;if(n===36286)return o.COMPRESSED_SIGNED_RED_GREEN_RGTC2_EXT}else return null;return n===1020?i.UNSIGNED_INT_24_8:i[n]!==void 0?i[n]:null}return{convert:e}}const B_={type:"move"};class yl{constructor(){this._targetRay=null,this._grip=null,this._hand=null}getHandSpace(){return this._hand===null&&(this._hand=new Xe,this._hand.matrixAutoUpdate=!1,this._hand.visible=!1,this._hand.joints={},this._hand.inputState={pinching:!1}),this._hand}getTargetRaySpace(){return this._targetRay===null&&(this._targetRay=new Xe,this._targetRay.matrixAutoUpdate=!1,this._targetRay.visible=!1,this._targetRay.hasLinearVelocity=!1,this._targetRay.linearVelocity=new D,this._targetRay.hasAngularVelocity=!1,this._targetRay.angularVelocity=new D),this._targetRay}getGripSpace(){return this._grip===null&&(this._grip=new Xe,this._grip.matrixAutoUpdate=!1,this._grip.visible=!1,this._grip.hasLinearVelocity=!1,this._grip.linearVelocity=new D,this._grip.hasAngularVelocity=!1,this._grip.angularVelocity=new D),this._grip}dispatchEvent(t){return this._targetRay!==null&&this._targetRay.dispatchEvent(t),this._grip!==null&&this._grip.dispatchEvent(t),this._hand!==null&&this._hand.dispatchEvent(t),this}connect(t){if(t&&t.hand){const e=this._hand;if(e)for(const n of t.hand.values())this._getHandJoint(e,n)}return this.dispatchEvent({type:"connected",data:t}),this}disconnect(t){return this.dispatchEvent({type:"disconnected",data:t}),this._targetRay!==null&&(this._targetRay.visible=!1),this._grip!==null&&(this._grip.visible=!1),this._hand!==null&&(this._hand.visible=!1),this}update(t,e,n){let s=null,o=null,a=null;const r=this._targetRay,c=this._grip,l=this._hand;if(t&&e.session.visibilityState!=="visible-blurred"){if(l&&t.hand){a=!0;for(const _ of t.hand.values()){const m=e.getJointPose(_,n),g=this._getHandJoint(l,_);m!==null&&(g.matrix.fromArray(m.transform.matrix),g.matrix.decompose(g.position,g.rotation,g.scale),g.matrixWorldNeedsUpdate=!0,g.jointRadius=m.radius),g.visible=m!==null}const u=l.joints["index-finger-tip"],d=l.joints["thumb-tip"],f=u.position.distanceTo(d.position),h=.02,p=.005;l.inputState.pinching&&f>h+p?(l.inputState.pinching=!1,this.dispatchEvent({type:"pinchend",handedness:t.handedness,target:this})):!l.inputState.pinching&&f<=h-p&&(l.inputState.pinching=!0,this.dispatchEvent({type:"pinchstart",handedness:t.handedness,target:this}))}else c!==null&&t.gripSpace&&(o=e.getPose(t.gripSpace,n),o!==null&&(c.matrix.fromArray(o.transform.matrix),c.matrix.decompose(c.position,c.rotation,c.scale),c.matrixWorldNeedsUpdate=!0,o.linearVelocity?(c.hasLinearVelocity=!0,c.linearVelocity.copy(o.linearVelocity)):c.hasLinearVelocity=!1,o.angularVelocity?(c.hasAngularVelocity=!0,c.angularVelocity.copy(o.angularVelocity)):c.hasAngularVelocity=!1));r!==null&&(s=e.getPose(t.targetRaySpace,n),s===null&&o!==null&&(s=o),s!==null&&(r.matrix.fromArray(s.transform.matrix),r.matrix.decompose(r.position,r.rotation,r.scale),r.matrixWorldNeedsUpdate=!0,s.linearVelocity?(r.hasLinearVelocity=!0,r.linearVelocity.copy(s.linearVelocity)):r.hasLinearVelocity=!1,s.angularVelocity?(r.hasAngularVelocity=!0,r.angularVelocity.copy(s.angularVelocity)):r.hasAngularVelocity=!1,this.dispatchEvent(B_)))}return r!==null&&(r.visible=s!==null),c!==null&&(c.visible=o!==null),l!==null&&(l.visible=a!==null),this}_getHandJoint(t,e){if(t.joints[e.jointName]===void 0){const n=new Xe;n.matrixAutoUpdate=!1,n.visible=!1,t.joints[e.jointName]=n,t.add(n)}return t.joints[e.jointName]}}const N_=`
void main() {

	gl_Position = vec4( position, 1.0 );

}`,F_=`
uniform sampler2DArray depthColor;
uniform float depthWidth;
uniform float depthHeight;

void main() {

	vec2 coord = vec2( gl_FragCoord.x / depthWidth, gl_FragCoord.y / depthHeight );

	if ( coord.x >= 1.0 ) {

		gl_FragDepth = texture( depthColor, vec3( coord.x - 1.0, coord.y, 1 ) ).r;

	} else {

		gl_FragDepth = texture( depthColor, vec3( coord.x, coord.y, 0 ) ).r;

	}

}`;class G_{constructor(){this.texture=null,this.mesh=null,this.depthNear=0,this.depthFar=0}init(t,e,n){if(this.texture===null){const s=new In,o=t.properties.get(s);o.__webglTexture=e.texture,(e.depthNear!==n.depthNear||e.depthFar!==n.depthFar)&&(this.depthNear=e.depthNear,this.depthFar=e.depthFar),this.texture=s}}getMesh(t){if(this.texture!==null&&this.mesh===null){const e=t.cameras[0].viewport,n=new Fe({vertexShader:N_,fragmentShader:F_,uniforms:{depthColor:{value:this.texture},depthWidth:{value:e.z},depthHeight:{value:e.w}}});this.mesh=new ve(new Uc(20,20),n)}return this.mesh}reset(){this.texture=null,this.mesh=null}getDepthTexture(){return this.texture}}class O_ extends mr{constructor(t,e){super();const n=this;let s=null,o=1,a=null,r="local-floor",c=1,l=null,u=null,d=null,f=null,h=null,p=null;const _=new G_,m=e.getContextAttributes();let g=null,S=null;const x=[],M=[],I=new bt;let P=null;const U=new ci;U.viewport=new be;const w=new ci;w.viewport=new be;const T=[U,w],A=new op;let b=null,E=null;this.cameraAutoUpdate=!0,this.enabled=!1,this.isPresenting=!1,this.getController=function(z){let q=x[z];return q===void 0&&(q=new yl,x[z]=q),q.getTargetRaySpace()},this.getControllerGrip=function(z){let q=x[z];return q===void 0&&(q=new yl,x[z]=q),q.getGripSpace()},this.getHand=function(z){let q=x[z];return q===void 0&&(q=new yl,x[z]=q),q.getHandSpace()};function y(z){const q=M.indexOf(z.inputSource);if(q===-1)return;const J=x[q];J!==void 0&&(J.update(z.inputSource,z.frame,l||a),J.dispatchEvent({type:z.type,data:z.inputSource}))}function v(){s.removeEventListener("select",y),s.removeEventListener("selectstart",y),s.removeEventListener("selectend",y),s.removeEventListener("squeeze",y),s.removeEventListener("squeezestart",y),s.removeEventListener("squeezeend",y),s.removeEventListener("end",v),s.removeEventListener("inputsourceschange",C);for(let z=0;z<x.length;z++){const q=M[z];q!==null&&(M[z]=null,x[z].disconnect(q))}b=null,E=null,_.reset(),t.setRenderTarget(g),h=null,f=null,d=null,s=null,S=null,k.stop(),n.isPresenting=!1,t.setPixelRatio(P),t.setSize(I.width,I.height,!1),n.dispatchEvent({type:"sessionend"})}this.setFramebufferScaleFactor=function(z){o=z,n.isPresenting===!0&&console.warn("THREE.WebXRManager: Cannot change framebuffer scale while presenting.")},this.setReferenceSpaceType=function(z){r=z,n.isPresenting===!0&&console.warn("THREE.WebXRManager: Cannot change reference space type while presenting.")},this.getReferenceSpace=function(){return l||a},this.setReferenceSpace=function(z){l=z},this.getBaseLayer=function(){return f!==null?f:h},this.getBinding=function(){return d},this.getFrame=function(){return p},this.getSession=function(){return s},this.setSession=async function(z){if(s=z,s!==null){if(g=t.getRenderTarget(),s.addEventListener("select",y),s.addEventListener("selectstart",y),s.addEventListener("selectend",y),s.addEventListener("squeeze",y),s.addEventListener("squeezestart",y),s.addEventListener("squeezeend",y),s.addEventListener("end",v),s.addEventListener("inputsourceschange",C),m.xrCompatible!==!0&&await e.makeXRCompatible(),P=t.getPixelRatio(),t.getSize(I),s.enabledFeatures!==void 0&&s.enabledFeatures.includes("layers")){let J=null,j=null,rt=null;m.depth&&(rt=m.stencil?e.DEPTH24_STENCIL8:e.DEPTH_COMPONENT24,J=m.stencil?1027:1026,j=m.stencil?1020:1014);const ft={colorFormat:e.RGBA8,depthFormat:rt,scaleFactor:o};d=new XRWebGLBinding(s,e),f=d.createProjectionLayer(ft),s.updateRenderState({layers:[f]}),t.setPixelRatio(1),t.setSize(f.textureWidth,f.textureHeight,!1),S=new li(f.textureWidth,f.textureHeight,{format:1023,type:1009,depthTexture:new xu(f.textureWidth,f.textureHeight,j,void 0,void 0,void 0,void 0,void 0,void 0,J),stencilBuffer:m.stencil,colorSpace:t.outputColorSpace,samples:m.antialias?4:0,resolveDepthBuffer:f.ignoreDepthValues===!1})}else{const J={antialias:m.antialias,alpha:!0,depth:m.depth,stencil:m.stencil,framebufferScaleFactor:o};h=new XRWebGLLayer(s,e,J),s.updateRenderState({baseLayer:h}),t.setPixelRatio(1),t.setSize(h.framebufferWidth,h.framebufferHeight,!1),S=new li(h.framebufferWidth,h.framebufferHeight,{format:1023,type:1009,colorSpace:t.outputColorSpace,stencilBuffer:m.stencil})}S.isXRRenderTarget=!0,this.setFoveation(c),l=null,a=await s.requestReferenceSpace(r),k.setContext(s),k.start(),n.isPresenting=!0,n.dispatchEvent({type:"sessionstart"})}},this.getEnvironmentBlendMode=function(){if(s!==null)return s.environmentBlendMode},this.getDepthTexture=function(){return _.getDepthTexture()};function C(z){for(let q=0;q<z.removed.length;q++){const J=z.removed[q],j=M.indexOf(J);j>=0&&(M[j]=null,x[j].disconnect(J))}for(let q=0;q<z.added.length;q++){const J=z.added[q];let j=M.indexOf(J);if(j===-1){for(let ft=0;ft<x.length;ft++)if(ft>=M.length){M.push(J),j=ft;break}else if(M[ft]===null){M[ft]=J,j=ft;break}if(j===-1)break}const rt=x[j];rt&&rt.connect(J)}}const G=new D,N=new D;function R(z,q,J){G.setFromMatrixPosition(q.matrixWorld),N.setFromMatrixPosition(J.matrixWorld);const j=G.distanceTo(N),rt=q.projectionMatrix.elements,ft=J.projectionMatrix.elements,vt=rt[14]/(rt[10]-1),dt=rt[14]/(rt[10]+1),lt=(rt[9]+1)/rt[5],gt=(rt[9]-1)/rt[5],V=(rt[8]-1)/rt[0],Ct=(ft[8]+1)/ft[0],_t=vt*V,Mt=vt*Ct,xt=j/(-V+Ct),Gt=xt*-V;if(q.matrixWorld.decompose(z.position,z.quaternion,z.scale),z.translateX(Gt),z.translateZ(xt),z.matrixWorld.compose(z.position,z.quaternion,z.scale),z.matrixWorldInverse.copy(z.matrixWorld).invert(),rt[10]===-1)z.projectionMatrix.copy(q.projectionMatrix),z.projectionMatrixInverse.copy(q.projectionMatrixInverse);else{const Rt=vt+xt,W=dt+xt,B=_t-Gt,nt=Mt+(j-Gt),Q=lt*dt/W*Rt,tt=gt*dt/W*Rt;z.projectionMatrix.makePerspective(B,nt,Q,tt,Rt,W),z.projectionMatrixInverse.copy(z.projectionMatrix).invert()}}function L(z,q){q===null?z.matrixWorld.copy(z.matrix):z.matrixWorld.multiplyMatrices(q.matrixWorld,z.matrix),z.matrixWorldInverse.copy(z.matrixWorld).invert()}this.updateCamera=function(z){if(s===null)return;let q=z.near,J=z.far;_.texture!==null&&(_.depthNear>0&&(q=_.depthNear),_.depthFar>0&&(J=_.depthFar)),A.near=w.near=U.near=q,A.far=w.far=U.far=J,(b!==A.near||E!==A.far)&&(s.updateRenderState({depthNear:A.near,depthFar:A.far}),b=A.near,E=A.far),U.layers.mask=z.layers.mask|2,w.layers.mask=z.layers.mask|4,A.layers.mask=U.layers.mask|w.layers.mask;const j=z.parent,rt=A.cameras;L(A,j);for(let ft=0;ft<rt.length;ft++)L(rt[ft],j);rt.length===2?R(A,U,w):A.projectionMatrix.copy(U.projectionMatrix),F(z,A,j)};function F(z,q,J){J===null?z.matrix.copy(q.matrixWorld):(z.matrix.copy(J.matrixWorld),z.matrix.invert(),z.matrix.multiply(q.matrixWorld)),z.matrix.decompose(z.position,z.quaternion,z.scale),z.updateMatrixWorld(!0),z.projectionMatrix.copy(q.projectionMatrix),z.projectionMatrixInverse.copy(q.projectionMatrixInverse),z.isPerspectiveCamera&&(z.fov=cr*2*Math.atan(1/z.projectionMatrix.elements[5]),z.zoom=1)}this.getCamera=function(){return A},this.getFoveation=function(){if(!(f===null&&h===null))return c},this.setFoveation=function(z){c=z,f!==null&&(f.fixedFoveation=z),h!==null&&h.fixedFoveation!==void 0&&(h.fixedFoveation=z)},this.hasDepthSensing=function(){return _.texture!==null},this.getDepthSensingMesh=function(){return _.getMesh(A)};let Y=null;function H(z,q){if(u=q.getViewerPose(l||a),p=q,u!==null){const J=u.views;h!==null&&(t.setRenderTargetFramebuffer(S,h.framebuffer),t.setRenderTarget(S));let j=!1;J.length!==A.cameras.length&&(A.cameras.length=0,j=!0);for(let ft=0;ft<J.length;ft++){const vt=J[ft];let dt=null;if(h!==null)dt=h.getViewport(vt);else{const gt=d.getViewSubImage(f,vt);dt=gt.viewport,ft===0&&(t.setRenderTargetTextures(S,gt.colorTexture,f.ignoreDepthValues?void 0:gt.depthStencilTexture),t.setRenderTarget(S))}let lt=T[ft];lt===void 0&&(lt=new ci,lt.layers.enable(ft),lt.viewport=new be,T[ft]=lt),lt.matrix.fromArray(vt.transform.matrix),lt.matrix.decompose(lt.position,lt.quaternion,lt.scale),lt.projectionMatrix.fromArray(vt.projectionMatrix),lt.projectionMatrixInverse.copy(lt.projectionMatrix).invert(),lt.viewport.set(dt.x,dt.y,dt.width,dt.height),ft===0&&(A.matrix.copy(lt.matrix),A.matrix.decompose(A.position,A.quaternion,A.scale)),j===!0&&A.cameras.push(lt)}const rt=s.enabledFeatures;if(rt&&rt.includes("depth-sensing")){const ft=d.getDepthInformation(J[0]);ft&&ft.isValid&&ft.texture&&_.init(t,ft,s.renderState)}}for(let J=0;J<x.length;J++){const j=M[J],rt=x[J];j!==null&&rt!==void 0&&rt.update(j,q,l||a)}Y&&Y(z,q),q.detectedPlanes&&n.dispatchEvent({type:"planesdetected",data:q}),p=null}const k=new df;k.setAnimationLoop(H),this.setAnimationLoop=function(z){Y=z},this.dispose=function(){}}}const js=new en,z_=new Nt;function H_(i,t){function e(m,g){m.matrixAutoUpdate===!0&&m.updateMatrix(),g.value.copy(m.matrix)}function n(m,g){g.color.getRGB(m.fogColor.value,Qh(i)),g.isFog?(m.fogNear.value=g.near,m.fogFar.value=g.far):g.isFogExp2&&(m.fogDensity.value=g.density)}function s(m,g,S,x,M){g.isMeshBasicMaterial||g.isMeshLambertMaterial?o(m,g):g.isMeshToonMaterial?(o(m,g),d(m,g)):g.isMeshPhongMaterial?(o(m,g),u(m,g)):g.isMeshStandardMaterial?(o(m,g),f(m,g),g.isMeshPhysicalMaterial&&h(m,g,M)):g.isMeshMatcapMaterial?(o(m,g),p(m,g)):g.isMeshDepthMaterial?o(m,g):g.isMeshDistanceMaterial?(o(m,g),_(m,g)):g.isMeshNormalMaterial?o(m,g):g.isLineBasicMaterial?(a(m,g),g.isLineDashedMaterial&&r(m,g)):g.isPointsMaterial?c(m,g,S,x):g.isSpriteMaterial?l(m,g):g.isShadowMaterial?(m.color.value.copy(g.color),m.opacity.value=g.opacity):g.isShaderMaterial&&(g.uniformsNeedUpdate=!1)}function o(m,g){m.opacity.value=g.opacity,g.color&&m.diffuse.value.copy(g.color),g.emissive&&m.emissive.value.copy(g.emissive).multiplyScalar(g.emissiveIntensity),g.map&&(m.map.value=g.map,e(g.map,m.mapTransform)),g.alphaMap&&(m.alphaMap.value=g.alphaMap,e(g.alphaMap,m.alphaMapTransform)),g.bumpMap&&(m.bumpMap.value=g.bumpMap,e(g.bumpMap,m.bumpMapTransform),m.bumpScale.value=g.bumpScale,g.side===1&&(m.bumpScale.value*=-1)),g.normalMap&&(m.normalMap.value=g.normalMap,e(g.normalMap,m.normalMapTransform),m.normalScale.value.copy(g.normalScale),g.side===1&&m.normalScale.value.negate()),g.displacementMap&&(m.displacementMap.value=g.displacementMap,e(g.displacementMap,m.displacementMapTransform),m.displacementScale.value=g.displacementScale,m.displacementBias.value=g.displacementBias),g.emissiveMap&&(m.emissiveMap.value=g.emissiveMap,e(g.emissiveMap,m.emissiveMapTransform)),g.specularMap&&(m.specularMap.value=g.specularMap,e(g.specularMap,m.specularMapTransform)),g.alphaTest>0&&(m.alphaTest.value=g.alphaTest);const S=t.get(g),x=S.envMap,M=S.envMapRotation;x&&(m.envMap.value=x,js.copy(M),js.x*=-1,js.y*=-1,js.z*=-1,x.isCubeTexture&&x.isRenderTargetTexture===!1&&(js.y*=-1,js.z*=-1),m.envMapRotation.value.setFromMatrix4(z_.makeRotationFromEuler(js)),m.flipEnvMap.value=x.isCubeTexture&&x.isRenderTargetTexture===!1?-1:1,m.reflectivity.value=g.reflectivity,m.ior.value=g.ior,m.refractionRatio.value=g.refractionRatio),g.lightMap&&(m.lightMap.value=g.lightMap,m.lightMapIntensity.value=g.lightMapIntensity,e(g.lightMap,m.lightMapTransform)),g.aoMap&&(m.aoMap.value=g.aoMap,m.aoMapIntensity.value=g.aoMapIntensity,e(g.aoMap,m.aoMapTransform))}function a(m,g){m.diffuse.value.copy(g.color),m.opacity.value=g.opacity,g.map&&(m.map.value=g.map,e(g.map,m.mapTransform))}function r(m,g){m.dashSize.value=g.dashSize,m.totalSize.value=g.dashSize+g.gapSize,m.scale.value=g.scale}function c(m,g,S,x){m.diffuse.value.copy(g.color),m.opacity.value=g.opacity,m.size.value=g.size*S,m.scale.value=x*.5,g.map&&(m.map.value=g.map,e(g.map,m.uvTransform)),g.alphaMap&&(m.alphaMap.value=g.alphaMap,e(g.alphaMap,m.alphaMapTransform)),g.alphaTest>0&&(m.alphaTest.value=g.alphaTest)}function l(m,g){m.diffuse.value.copy(g.color),m.opacity.value=g.opacity,m.rotation.value=g.rotation,g.map&&(m.map.value=g.map,e(g.map,m.mapTransform)),g.alphaMap&&(m.alphaMap.value=g.alphaMap,e(g.alphaMap,m.alphaMapTransform)),g.alphaTest>0&&(m.alphaTest.value=g.alphaTest)}function u(m,g){m.specular.value.copy(g.specular),m.shininess.value=Math.max(g.shininess,1e-4)}function d(m,g){g.gradientMap&&(m.gradientMap.value=g.gradientMap)}function f(m,g){m.metalness.value=g.metalness,g.metalnessMap&&(m.metalnessMap.value=g.metalnessMap,e(g.metalnessMap,m.metalnessMapTransform)),m.roughness.value=g.roughness,g.roughnessMap&&(m.roughnessMap.value=g.roughnessMap,e(g.roughnessMap,m.roughnessMapTransform)),g.envMap&&(m.envMapIntensity.value=g.envMapIntensity)}function h(m,g,S){m.ior.value=g.ior,g.sheen>0&&(m.sheenColor.value.copy(g.sheenColor).multiplyScalar(g.sheen),m.sheenRoughness.value=g.sheenRoughness,g.sheenColorMap&&(m.sheenColorMap.value=g.sheenColorMap,e(g.sheenColorMap,m.sheenColorMapTransform)),g.sheenRoughnessMap&&(m.sheenRoughnessMap.value=g.sheenRoughnessMap,e(g.sheenRoughnessMap,m.sheenRoughnessMapTransform))),g.clearcoat>0&&(m.clearcoat.value=g.clearcoat,m.clearcoatRoughness.value=g.clearcoatRoughness,g.clearcoatMap&&(m.clearcoatMap.value=g.clearcoatMap,e(g.clearcoatMap,m.clearcoatMapTransform)),g.clearcoatRoughnessMap&&(m.clearcoatRoughnessMap.value=g.clearcoatRoughnessMap,e(g.clearcoatRoughnessMap,m.clearcoatRoughnessMapTransform)),g.clearcoatNormalMap&&(m.clearcoatNormalMap.value=g.clearcoatNormalMap,e(g.clearcoatNormalMap,m.clearcoatNormalMapTransform),m.clearcoatNormalScale.value.copy(g.clearcoatNormalScale),g.side===1&&m.clearcoatNormalScale.value.negate())),g.dispersion>0&&(m.dispersion.value=g.dispersion),g.iridescence>0&&(m.iridescence.value=g.iridescence,m.iridescenceIOR.value=g.iridescenceIOR,m.iridescenceThicknessMinimum.value=g.iridescenceThicknessRange[0],m.iridescenceThicknessMaximum.value=g.iridescenceThicknessRange[1],g.iridescenceMap&&(m.iridescenceMap.value=g.iridescenceMap,e(g.iridescenceMap,m.iridescenceMapTransform)),g.iridescenceThicknessMap&&(m.iridescenceThicknessMap.value=g.iridescenceThicknessMap,e(g.iridescenceThicknessMap,m.iridescenceThicknessMapTransform))),g.transmission>0&&(m.transmission.value=g.transmission,m.transmissionSamplerMap.value=S.texture,m.transmissionSamplerSize.value.set(S.width,S.height),g.transmissionMap&&(m.transmissionMap.value=g.transmissionMap,e(g.transmissionMap,m.transmissionMapTransform)),m.thickness.value=g.thickness,g.thicknessMap&&(m.thicknessMap.value=g.thicknessMap,e(g.thicknessMap,m.thicknessMapTransform)),m.attenuationDistance.value=g.attenuationDistance,m.attenuationColor.value.copy(g.attenuationColor)),g.anisotropy>0&&(m.anisotropyVector.value.set(g.anisotropy*Math.cos(g.anisotropyRotation),g.anisotropy*Math.sin(g.anisotropyRotation)),g.anisotropyMap&&(m.anisotropyMap.value=g.anisotropyMap,e(g.anisotropyMap,m.anisotropyMapTransform))),m.specularIntensity.value=g.specularIntensity,m.specularColor.value.copy(g.specularColor),g.specularColorMap&&(m.specularColorMap.value=g.specularColorMap,e(g.specularColorMap,m.specularColorMapTransform)),g.specularIntensityMap&&(m.specularIntensityMap.value=g.specularIntensityMap,e(g.specularIntensityMap,m.specularIntensityMapTransform))}function p(m,g){g.matcap&&(m.matcap.value=g.matcap)}function _(m,g){const S=t.get(g).light;m.referencePosition.value.setFromMatrixPosition(S.matrixWorld),m.nearDistance.value=S.shadow.camera.near,m.farDistance.value=S.shadow.camera.far}return{refreshFogUniforms:n,refreshMaterialUniforms:s}}function k_(i,t,e,n){let s={},o={},a=[];const r=i.getParameter(i.MAX_UNIFORM_BUFFER_BINDINGS);function c(S,x){const M=x.program;n.uniformBlockBinding(S,M)}function l(S,x){let M=s[S.id];M===void 0&&(p(S),M=u(S),s[S.id]=M,S.addEventListener("dispose",m));const I=x.program;n.updateUBOMapping(S,I);const P=t.render.frame;o[S.id]!==P&&(f(S),o[S.id]=P)}function u(S){const x=d();S.__bindingPointIndex=x;const M=i.createBuffer(),I=S.__size,P=S.usage;return i.bindBuffer(i.UNIFORM_BUFFER,M),i.bufferData(i.UNIFORM_BUFFER,I,P),i.bindBuffer(i.UNIFORM_BUFFER,null),i.bindBufferBase(i.UNIFORM_BUFFER,x,M),M}function d(){for(let S=0;S<r;S++)if(a.indexOf(S)===-1)return a.push(S),S;return console.error("THREE.WebGLRenderer: Maximum number of simultaneously usable uniforms groups reached."),0}function f(S){const x=s[S.id],M=S.uniforms,I=S.__cache;i.bindBuffer(i.UNIFORM_BUFFER,x);for(let P=0,U=M.length;P<U;P++){const w=Array.isArray(M[P])?M[P]:[M[P]];for(let T=0,A=w.length;T<A;T++){const b=w[T];if(h(b,P,T,I)===!0){const E=b.__offset,y=Array.isArray(b.value)?b.value:[b.value];let v=0;for(let C=0;C<y.length;C++){const G=y[C],N=_(G);typeof G=="number"||typeof G=="boolean"?(b.__data[0]=G,i.bufferSubData(i.UNIFORM_BUFFER,E+v,b.__data)):G.isMatrix3?(b.__data[0]=G.elements[0],b.__data[1]=G.elements[1],b.__data[2]=G.elements[2],b.__data[3]=0,b.__data[4]=G.elements[3],b.__data[5]=G.elements[4],b.__data[6]=G.elements[5],b.__data[7]=0,b.__data[8]=G.elements[6],b.__data[9]=G.elements[7],b.__data[10]=G.elements[8],b.__data[11]=0):(G.toArray(b.__data,v),v+=N.storage/Float32Array.BYTES_PER_ELEMENT)}i.bufferSubData(i.UNIFORM_BUFFER,E,b.__data)}}}i.bindBuffer(i.UNIFORM_BUFFER,null)}function h(S,x,M,I){const P=S.value,U=x+"_"+M;if(I[U]===void 0)return typeof P=="number"||typeof P=="boolean"?I[U]=P:I[U]=P.clone(),!0;{const w=I[U];if(typeof P=="number"||typeof P=="boolean"){if(w!==P)return I[U]=P,!0}else if(w.equals(P)===!1)return w.copy(P),!0}return!1}function p(S){const x=S.uniforms;let M=0;const I=16;for(let U=0,w=x.length;U<w;U++){const T=Array.isArray(x[U])?x[U]:[x[U]];for(let A=0,b=T.length;A<b;A++){const E=T[A],y=Array.isArray(E.value)?E.value:[E.value];for(let v=0,C=y.length;v<C;v++){const G=y[v],N=_(G),R=M%I,L=R%N.boundary,F=R+L;M+=L,F!==0&&I-F<N.storage&&(M+=I-F),E.__data=new Float32Array(N.storage/Float32Array.BYTES_PER_ELEMENT),E.__offset=M,M+=N.storage}}}const P=M%I;return P>0&&(M+=I-P),S.__size=M,S.__cache={},this}function _(S){const x={boundary:0,storage:0};return typeof S=="number"||typeof S=="boolean"?(x.boundary=4,x.storage=4):S.isVector2?(x.boundary=8,x.storage=8):S.isVector3||S.isColor?(x.boundary=16,x.storage=12):S.isVector4?(x.boundary=16,x.storage=16):S.isMatrix3?(x.boundary=48,x.storage=48):S.isMatrix4?(x.boundary=64,x.storage=64):S.isTexture?console.warn("THREE.WebGLRenderer: Texture samplers can not be part of an uniforms group."):console.warn("THREE.WebGLRenderer: Unsupported uniform value type.",S),x}function m(S){const x=S.target;x.removeEventListener("dispose",m);const M=a.indexOf(x.__bindingPointIndex);a.splice(M,1),i.deleteBuffer(s[x.id]),delete s[x.id],delete o[x.id]}function g(){for(const S in s)i.deleteBuffer(s[S]);a=[],s={},o={}}return{bind:c,update:l,dispose:g}}class Cx{constructor(t={}){const{canvas:e=i0(),context:n=null,depth:s=!0,stencil:o=!1,alpha:a=!1,antialias:r=!1,premultipliedAlpha:c=!0,preserveDrawingBuffer:l=!1,powerPreference:u="default",failIfMajorPerformanceCaveat:d=!1,reverseDepthBuffer:f=!1}=t;this.isWebGLRenderer=!0;let h;if(n!==null){if(typeof WebGLRenderingContext<"u"&&n instanceof WebGLRenderingContext)throw new Error("THREE.WebGLRenderer: WebGL 1 is not supported since r163.");h=n.getContextAttributes().alpha}else h=a;const p=new Uint32Array(4),_=new Int32Array(4);let m=null,g=null;const S=[],x=[];this.domElement=e,this.debug={checkShaderErrors:!0,onShaderError:null},this.autoClear=!0,this.autoClearColor=!0,this.autoClearDepth=!0,this.autoClearStencil=!0,this.sortObjects=!0,this.clippingPlanes=[],this.localClippingEnabled=!1,this._outputColorSpace=Ai,this.toneMapping=0,this.toneMappingExposure=1;const M=this;let I=!1,P=0,U=0,w=null,T=-1,A=null;const b=new be,E=new be;let y=null;const v=new zt(0);let C=0,G=e.width,N=e.height,R=1,L=null,F=null;const Y=new be(0,0,G,N),H=new be(0,0,G,N);let k=!1;const z=new vu;let q=!1,J=!1;this.transmissionResolutionScale=1;const j=new Nt,rt=new Nt,ft=new D,vt=new be,dt={background:null,fog:null,environment:null,overrideMaterial:null,isScene:!0};let lt=!1;function gt(){return w===null?R:1}let V=n;function Ct(O,et){return e.getContext(O,et)}try{const O={alpha:!0,depth:s,stencil:o,antialias:r,premultipliedAlpha:c,preserveDrawingBuffer:l,powerPreference:u,failIfMajorPerformanceCaveat:d};if("setAttribute"in e&&e.setAttribute("data-engine","three.js r172"),e.addEventListener("webglcontextlost",mt,!1),e.addEventListener("webglcontextrestored",Ut,!1),e.addEventListener("webglcontextcreationerror",Dt,!1),V===null){const et="webgl2";if(V=Ct(et,O),V===null)throw Ct(et)?new Error("Error creating WebGL context with your selected attributes."):new Error("Error creating WebGL context.")}}catch(O){throw console.error("THREE.WebGLRenderer: "+O.message),O}let _t,Mt,xt,Gt,Rt,W,B,nt,Q,tt,$,pt,ut,ht,Tt,K,st,St,Ot,yt,Zt,Lt,jt,Z;function At(){_t=new j1(V),_t.init(),Lt=new U_(V,_t),Mt=new K1(V,_t,t,Lt),xt=new I_(V,_t),Mt.reverseDepthBuffer&&f&&xt.buffers.depth.setReversed(!0),Gt=new eg(V),Rt=new x_,W=new D_(V,_t,xt,Rt,Mt,Lt,Gt),B=new q1(M),nt=new Q1(M),Q=new cp(V),jt=new W1(V,Q),tt=new J1(V,Q,Gt,jt),$=new ig(V,tt,Q,Gt),Ot=new ng(V,Mt,W),K=new X1(Rt),pt=new v_(M,B,nt,_t,Mt,jt,K),ut=new H_(M,Rt),ht=new S_,Tt=new b_(_t),St=new V1(M,B,nt,xt,$,h,c),st=new L_(M,$,Mt),Z=new k_(V,Gt,Mt,xt),yt=new Y1(V,_t,Gt),Zt=new tg(V,_t,Gt),Gt.programs=pt.programs,M.capabilities=Mt,M.extensions=_t,M.properties=Rt,M.renderLists=ht,M.shadowMap=st,M.state=xt,M.info=Gt}At();const ot=new O_(M,V);this.xr=ot,this.getContext=function(){return V},this.getContextAttributes=function(){return V.getContextAttributes()},this.forceContextLoss=function(){const O=_t.get("WEBGL_lose_context");O&&O.loseContext()},this.forceContextRestore=function(){const O=_t.get("WEBGL_lose_context");O&&O.restoreContext()},this.getPixelRatio=function(){return R},this.setPixelRatio=function(O){O!==void 0&&(R=O,this.setSize(G,N,!1))},this.getSize=function(O){return O.set(G,N)},this.setSize=function(O,et,at=!0){if(ot.isPresenting){console.warn("THREE.WebGLRenderer: Can't change size while VR device is presenting.");return}G=O,N=et,e.width=Math.floor(O*R),e.height=Math.floor(et*R),at===!0&&(e.style.width=O+"px",e.style.height=et+"px"),this.setViewport(0,0,O,et)},this.getDrawingBufferSize=function(O){return O.set(G*R,N*R).floor()},this.setDrawingBufferSize=function(O,et,at){G=O,N=et,R=at,e.width=Math.floor(O*at),e.height=Math.floor(et*at),this.setViewport(0,0,O,et)},this.getCurrentViewport=function(O){return O.copy(b)},this.getViewport=function(O){return O.copy(Y)},this.setViewport=function(O,et,at,ct){O.isVector4?Y.set(O.x,O.y,O.z,O.w):Y.set(O,et,at,ct),xt.viewport(b.copy(Y).multiplyScalar(R).round())},this.getScissor=function(O){return O.copy(H)},this.setScissor=function(O,et,at,ct){O.isVector4?H.set(O.x,O.y,O.z,O.w):H.set(O,et,at,ct),xt.scissor(E.copy(H).multiplyScalar(R).round())},this.getScissorTest=function(){return k},this.setScissorTest=function(O){xt.setScissorTest(k=O)},this.setOpaqueSort=function(O){L=O},this.setTransparentSort=function(O){F=O},this.getClearColor=function(O){return O.copy(St.getClearColor())},this.setClearColor=function(){St.setClearColor.apply(St,arguments)},this.getClearAlpha=function(){return St.getClearAlpha()},this.setClearAlpha=function(){St.setClearAlpha.apply(St,arguments)},this.clear=function(O=!0,et=!0,at=!0){let ct=0;if(O){let it=!1;if(w!==null){const Et=w.texture.format;it=Et===1033||Et===1031||Et===1029}if(it){const Et=w.texture.type,Bt=Et===1009||Et===1014||Et===1012||Et===1020||Et===1017||Et===1018,Ht=St.getClearColor(),kt=St.getClearAlpha(),te=Ht.r,ee=Ht.g,qt=Ht.b;Bt?(p[0]=te,p[1]=ee,p[2]=qt,p[3]=kt,V.clearBufferuiv(V.COLOR,0,p)):(_[0]=te,_[1]=ee,_[2]=qt,_[3]=kt,V.clearBufferiv(V.COLOR,0,_))}else ct|=V.COLOR_BUFFER_BIT}et&&(ct|=V.DEPTH_BUFFER_BIT),at&&(ct|=V.STENCIL_BUFFER_BIT,this.state.buffers.stencil.setMask(4294967295)),V.clear(ct)},this.clearColor=function(){this.clear(!0,!1,!1)},this.clearDepth=function(){this.clear(!1,!0,!1)},this.clearStencil=function(){this.clear(!1,!1,!0)},this.dispose=function(){e.removeEventListener("webglcontextlost",mt,!1),e.removeEventListener("webglcontextrestored",Ut,!1),e.removeEventListener("webglcontextcreationerror",Dt,!1),St.dispose(),ht.dispose(),Tt.dispose(),Rt.dispose(),B.dispose(),nt.dispose(),$.dispose(),jt.dispose(),Z.dispose(),pt.dispose(),ot.dispose(),ot.removeEventListener("sessionstart",ui),ot.removeEventListener("sessionend",Wi),qn.stop()};function mt(O){O.preventDefault(),console.log("THREE.WebGLRenderer: Context Lost."),I=!0}function Ut(){console.log("THREE.WebGLRenderer: Context Restored."),I=!1;const O=Gt.autoReset,et=st.enabled,at=st.autoUpdate,ct=st.needsUpdate,it=st.type;At(),Gt.autoReset=O,st.enabled=et,st.autoUpdate=at,st.needsUpdate=ct,st.type=it}function Dt(O){console.error("THREE.WebGLRenderer: A WebGL context could not be created. Reason: ",O.statusMessage)}function Jt(O){const et=O.target;et.removeEventListener("dispose",Jt),Kt(et)}function Kt(O){Yt(O),Rt.remove(O)}function Yt(O){const et=Rt.get(O).programs;et!==void 0&&(et.forEach(function(at){pt.releaseProgram(at)}),O.isShaderMaterial&&pt.releaseShaderCache(O))}this.renderBufferDirect=function(O,et,at,ct,it,Et){et===null&&(et=dt);const Bt=it.isMesh&&it.matrixWorld.determinant()<0,Ht=Bf(O,et,at,ct,it);xt.setMaterial(ct,Bt);let kt=at.index,te=1;if(ct.wireframe===!0){if(kt=tt.getWireframeAttribute(at),kt===void 0)return;te=2}const ee=at.drawRange,qt=at.attributes.position;let de=ee.start*te,xe=(ee.start+ee.count)*te;Et!==null&&(de=Math.max(de,Et.start*te),xe=Math.min(xe,(Et.start+Et.count)*te)),kt!==null?(de=Math.max(de,0),xe=Math.min(xe,kt.count)):qt!=null&&(de=Math.max(de,0),xe=Math.min(xe,qt.count));const qe=xe-de;if(qe<0||qe===1/0)return;jt.setup(it,ct,Ht,at,kt);let Oe,me=yt;if(kt!==null&&(Oe=Q.get(kt),me=Zt,me.setIndex(Oe)),it.isMesh)ct.wireframe===!0?(xt.setLineWidth(ct.wireframeLinewidth*gt()),me.setMode(V.LINES)):me.setMode(V.TRIANGLES);else if(it.isLine){let $t=ct.linewidth;$t===void 0&&($t=1),xt.setLineWidth($t*gt()),it.isLineSegments?me.setMode(V.LINES):it.isLineLoop?me.setMode(V.LINE_LOOP):me.setMode(V.LINE_STRIP)}else it.isPoints?me.setMode(V.POINTS):it.isSprite&&me.setMode(V.TRIANGLES);if(it.isBatchedMesh)if(it._multiDrawInstances!==null)me.renderMultiDrawInstances(it._multiDrawStarts,it._multiDrawCounts,it._multiDrawCount,it._multiDrawInstances);else if(_t.get("WEBGL_multi_draw"))me.renderMultiDraw(it._multiDrawStarts,it._multiDrawCounts,it._multiDrawCount);else{const $t=it._multiDrawStarts,_n=it._multiDrawCounts,Me=it._multiDrawCount,Li=kt?Q.get(kt).bytesPerElement:1,_o=Rt.get(ct).currentProgram.getUniforms();for(let $n=0;$n<Me;$n++)_o.setValue(V,"_gl_DrawID",$n),me.render($t[$n]/Li,_n[$n])}else if(it.isInstancedMesh)me.renderInstances(de,qe,it.count);else if(at.isInstancedBufferGeometry){const $t=at._maxInstanceCount!==void 0?at._maxInstanceCount:1/0,_n=Math.min(at.instanceCount,$t);me.renderInstances(de,qe,_n)}else me.render(de,qe)};function Vt(O,et,at){O.transparent===!0&&O.side===2&&O.forceSinglePass===!1?(O.side=1,O.needsUpdate=!0,ha(O,et,at),O.side=0,O.needsUpdate=!0,ha(O,et,at),O.side=2):ha(O,et,at)}this.compile=function(O,et,at=null){at===null&&(at=O),g=Tt.get(at),g.init(et),x.push(g),at.traverseVisible(function(it){it.isLight&&it.layers.test(et.layers)&&(g.pushLight(it),it.castShadow&&g.pushShadow(it))}),O!==at&&O.traverseVisible(function(it){it.isLight&&it.layers.test(et.layers)&&(g.pushLight(it),it.castShadow&&g.pushShadow(it))}),g.setupLights();const ct=new Set;return O.traverse(function(it){if(!(it.isMesh||it.isPoints||it.isLine||it.isSprite))return;const Et=it.material;if(Et)if(Array.isArray(Et))for(let Bt=0;Bt<Et.length;Bt++){const Ht=Et[Bt];Vt(Ht,at,it),ct.add(Ht)}else Vt(Et,at,it),ct.add(Et)}),x.pop(),g=null,ct},this.compileAsync=function(O,et,at=null){const ct=this.compile(O,et,at);return new Promise(it=>{function Et(){if(ct.forEach(function(Bt){Rt.get(Bt).currentProgram.isReady()&&ct.delete(Bt)}),ct.size===0){it(O);return}setTimeout(Et,10)}_t.get("KHR_parallel_shader_compile")!==null?Et():setTimeout(Et,10)})};let se=null;function Ge(O){se&&se(O)}function ui(){qn.stop()}function Wi(){qn.start()}const qn=new df;qn.setAnimationLoop(Ge),typeof self<"u"&&qn.setContext(self),this.setAnimationLoop=function(O){se=O,ot.setAnimationLoop(O),O===null?qn.stop():qn.start()},ot.addEventListener("sessionstart",ui),ot.addEventListener("sessionend",Wi),this.render=function(O,et){if(et!==void 0&&et.isCamera!==!0){console.error("THREE.WebGLRenderer.render: camera is not an instance of THREE.Camera.");return}if(I===!0)return;if(O.matrixWorldAutoUpdate===!0&&O.updateMatrixWorld(),et.parent===null&&et.matrixWorldAutoUpdate===!0&&et.updateMatrixWorld(),ot.enabled===!0&&ot.isPresenting===!0&&(ot.cameraAutoUpdate===!0&&ot.updateCamera(et),et=ot.getCamera()),O.isScene===!0&&O.onBeforeRender(M,O,et,w),g=Tt.get(O,x.length),g.init(et),x.push(g),rt.multiplyMatrices(et.projectionMatrix,et.matrixWorldInverse),z.setFromProjectionMatrix(rt),J=this.localClippingEnabled,q=K.init(this.clippingPlanes,J),m=ht.get(O,S.length),m.init(),S.push(m),ot.enabled===!0&&ot.isPresenting===!0){const Et=M.xr.getDepthSensingMesh();Et!==null&&Ys(Et,et,-1/0,M.sortObjects)}Ys(O,et,0,M.sortObjects),m.finish(),M.sortObjects===!0&&m.sort(L,F),lt=ot.enabled===!1||ot.isPresenting===!1||ot.hasDepthSensing()===!1,lt&&St.addToRenderList(m,O),this.info.render.frame++,q===!0&&K.beginShadows();const at=g.state.shadowsArray;st.render(at,O,et),q===!0&&K.endShadows(),this.info.autoReset===!0&&this.info.reset();const ct=m.opaque,it=m.transmissive;if(g.setupLights(),et.isArrayCamera){const Et=et.cameras;if(it.length>0)for(let Bt=0,Ht=Et.length;Bt<Ht;Bt++){const kt=Et[Bt];ua(ct,it,O,kt)}lt&&St.render(O);for(let Bt=0,Ht=Et.length;Bt<Ht;Bt++){const kt=Et[Bt];_r(m,O,kt,kt.viewport)}}else it.length>0&&ua(ct,it,O,et),lt&&St.render(O),_r(m,O,et);w!==null&&U===0&&(W.updateMultisampleRenderTarget(w),W.updateRenderTargetMipmap(w)),O.isScene===!0&&O.onAfterRender(M,O,et),jt.resetDefaultState(),T=-1,A=null,x.pop(),x.length>0?(g=x[x.length-1],q===!0&&K.setGlobalState(M.clippingPlanes,g.state.camera)):g=null,S.pop(),S.length>0?m=S[S.length-1]:m=null};function Ys(O,et,at,ct){if(O.visible===!1)return;if(O.layers.test(et.layers)){if(O.isGroup)at=O.renderOrder;else if(O.isLOD)O.autoUpdate===!0&&O.update(et);else if(O.isLight)g.pushLight(O),O.castShadow&&g.pushShadow(O);else if(O.isSprite){if(!O.frustumCulled||z.intersectsSprite(O)){ct&&vt.setFromMatrixPosition(O.matrixWorld).applyMatrix4(rt);const Bt=$.update(O),Ht=O.material;Ht.visible&&m.push(O,Bt,Ht,at,vt.z,null)}}else if((O.isMesh||O.isLine||O.isPoints)&&(!O.frustumCulled||z.intersectsObject(O))){const Bt=$.update(O),Ht=O.material;if(ct&&(O.boundingSphere!==void 0?(O.boundingSphere===null&&O.computeBoundingSphere(),vt.copy(O.boundingSphere.center)):(Bt.boundingSphere===null&&Bt.computeBoundingSphere(),vt.copy(Bt.boundingSphere.center)),vt.applyMatrix4(O.matrixWorld).applyMatrix4(rt)),Array.isArray(Ht)){const kt=Bt.groups;for(let te=0,ee=kt.length;te<ee;te++){const qt=kt[te],de=Ht[qt.materialIndex];de&&de.visible&&m.push(O,Bt,de,at,vt.z,qt)}}else Ht.visible&&m.push(O,Bt,Ht,at,vt.z,null)}}const Et=O.children;for(let Bt=0,Ht=Et.length;Bt<Ht;Bt++)Ys(Et[Bt],et,at,ct)}function _r(O,et,at,ct){const it=O.opaque,Et=O.transmissive,Bt=O.transparent;g.setupLightsView(at),q===!0&&K.setGlobalState(M.clippingPlanes,at),ct&&xt.viewport(b.copy(ct)),it.length>0&&go(it,et,at),Et.length>0&&go(Et,et,at),Bt.length>0&&go(Bt,et,at),xt.buffers.depth.setTest(!0),xt.buffers.depth.setMask(!0),xt.buffers.color.setMask(!0),xt.setPolygonOffset(!1)}function ua(O,et,at,ct){if((at.isScene===!0?at.overrideMaterial:null)!==null)return;g.state.transmissionRenderTarget[ct.id]===void 0&&(g.state.transmissionRenderTarget[ct.id]=new li(1,1,{generateMipmaps:!0,type:_t.has("EXT_color_buffer_half_float")||_t.has("EXT_color_buffer_float")?1016:1009,minFilter:1008,samples:4,stencilBuffer:o,resolveDepthBuffer:!1,resolveStencilBuffer:!1,colorSpace:fe.workingColorSpace}));const Et=g.state.transmissionRenderTarget[ct.id],Bt=ct.viewport||b;Et.setSize(Bt.z*M.transmissionResolutionScale,Bt.w*M.transmissionResolutionScale);const Ht=M.getRenderTarget();M.setRenderTarget(Et),M.getClearColor(v),C=M.getClearAlpha(),C<1&&M.setClearColor(16777215,.5),M.clear(),lt&&St.render(at);const kt=M.toneMapping;M.toneMapping=0;const te=ct.viewport;if(ct.viewport!==void 0&&(ct.viewport=void 0),g.setupLightsView(ct),q===!0&&K.setGlobalState(M.clippingPlanes,ct),go(O,at,ct),W.updateMultisampleRenderTarget(Et),W.updateRenderTargetMipmap(Et),_t.has("WEBGL_multisampled_render_to_texture")===!1){let ee=!1;for(let qt=0,de=et.length;qt<de;qt++){const xe=et[qt],qe=xe.object,Oe=xe.geometry,me=xe.material,$t=xe.group;if(me.side===2&&qe.layers.test(ct.layers)){const _n=me.side;me.side=1,me.needsUpdate=!0,da(qe,at,ct,Oe,me,$t),me.side=_n,me.needsUpdate=!0,ee=!0}}ee===!0&&(W.updateMultisampleRenderTarget(Et),W.updateRenderTargetMipmap(Et))}M.setRenderTarget(Ht),M.setClearColor(v,C),te!==void 0&&(ct.viewport=te),M.toneMapping=kt}function go(O,et,at){const ct=et.isScene===!0?et.overrideMaterial:null;for(let it=0,Et=O.length;it<Et;it++){const Bt=O[it],Ht=Bt.object,kt=Bt.geometry,te=ct===null?Bt.material:ct,ee=Bt.group;Ht.layers.test(at.layers)&&da(Ht,et,at,kt,te,ee)}}function da(O,et,at,ct,it,Et){O.onBeforeRender(M,et,at,ct,it,Et),O.modelViewMatrix.multiplyMatrices(at.matrixWorldInverse,O.matrixWorld),O.normalMatrix.getNormalMatrix(O.modelViewMatrix),it.onBeforeRender(M,et,at,ct,O,Et),it.transparent===!0&&it.side===2&&it.forceSinglePass===!1?(it.side=1,it.needsUpdate=!0,M.renderBufferDirect(at,et,ct,it,O,Et),it.side=0,it.needsUpdate=!0,M.renderBufferDirect(at,et,ct,it,O,Et),it.side=2):M.renderBufferDirect(at,et,ct,it,O,Et),O.onAfterRender(M,et,at,ct,it,Et)}function ha(O,et,at){et.isScene!==!0&&(et=dt);const ct=Rt.get(O),it=g.state.lights,Et=g.state.shadowsArray,Bt=it.state.version,Ht=pt.getParameters(O,it.state,Et,et,at),kt=pt.getProgramCacheKey(Ht);let te=ct.programs;ct.environment=O.isMeshStandardMaterial?et.environment:null,ct.fog=et.fog,ct.envMap=(O.isMeshStandardMaterial?nt:B).get(O.envMap||ct.environment),ct.envMapRotation=ct.environment!==null&&O.envMap===null?et.environmentRotation:O.envMapRotation,te===void 0&&(O.addEventListener("dispose",Jt),te=new Map,ct.programs=te);let ee=te.get(kt);if(ee!==void 0){if(ct.currentProgram===ee&&ct.lightsStateVersion===Bt)return Ou(O,Ht),ee}else Ht.uniforms=pt.getUniforms(O),O.onBeforeCompile(Ht,M),ee=pt.acquireProgram(Ht,kt),te.set(kt,ee),ct.uniforms=Ht.uniforms;const qt=ct.uniforms;return(!O.isShaderMaterial&&!O.isRawShaderMaterial||O.clipping===!0)&&(qt.clippingPlanes=K.uniform),Ou(O,Ht),ct.needsLights=Ff(O),ct.lightsStateVersion=Bt,ct.needsLights&&(qt.ambientLightColor.value=it.state.ambient,qt.lightProbe.value=it.state.probe,qt.directionalLights.value=it.state.directional,qt.directionalLightShadows.value=it.state.directionalShadow,qt.spotLights.value=it.state.spot,qt.spotLightShadows.value=it.state.spotShadow,qt.rectAreaLights.value=it.state.rectArea,qt.ltc_1.value=it.state.rectAreaLTC1,qt.ltc_2.value=it.state.rectAreaLTC2,qt.pointLights.value=it.state.point,qt.pointLightShadows.value=it.state.pointShadow,qt.hemisphereLights.value=it.state.hemi,qt.directionalShadowMap.value=it.state.directionalShadowMap,qt.directionalShadowMatrix.value=it.state.directionalShadowMatrix,qt.spotShadowMap.value=it.state.spotShadowMap,qt.spotLightMatrix.value=it.state.spotLightMatrix,qt.spotLightMap.value=it.state.spotLightMap,qt.pointShadowMap.value=it.state.pointShadowMap,qt.pointShadowMatrix.value=it.state.pointShadowMatrix),ct.currentProgram=ee,ct.uniformsList=null,ee}function Gu(O){if(O.uniformsList===null){const et=O.currentProgram.getUniforms();O.uniformsList=vc.seqWithValue(et.seq,O.uniforms)}return O.uniformsList}function Ou(O,et){const at=Rt.get(O);at.outputColorSpace=et.outputColorSpace,at.batching=et.batching,at.batchingColor=et.batchingColor,at.instancing=et.instancing,at.instancingColor=et.instancingColor,at.instancingMorph=et.instancingMorph,at.skinning=et.skinning,at.morphTargets=et.morphTargets,at.morphNormals=et.morphNormals,at.morphColors=et.morphColors,at.morphTargetsCount=et.morphTargetsCount,at.numClippingPlanes=et.numClippingPlanes,at.numIntersection=et.numClipIntersection,at.vertexAlphas=et.vertexAlphas,at.vertexTangents=et.vertexTangents,at.toneMapping=et.toneMapping}function Bf(O,et,at,ct,it){et.isScene!==!0&&(et=dt),W.resetTextureUnits();const Et=et.fog,Bt=ct.isMeshStandardMaterial?et.environment:null,Ht=w===null?M.outputColorSpace:w.isXRRenderTarget===!0?w.texture.colorSpace:ar,kt=(ct.isMeshStandardMaterial?nt:B).get(ct.envMap||Bt),te=ct.vertexColors===!0&&!!at.attributes.color&&at.attributes.color.itemSize===4,ee=!!at.attributes.tangent&&(!!ct.normalMap||ct.anisotropy>0),qt=!!at.morphAttributes.position,de=!!at.morphAttributes.normal,xe=!!at.morphAttributes.color;let qe=0;ct.toneMapped&&(w===null||w.isXRRenderTarget===!0)&&(qe=M.toneMapping);const Oe=at.morphAttributes.position||at.morphAttributes.normal||at.morphAttributes.color,me=Oe!==void 0?Oe.length:0,$t=Rt.get(ct),_n=g.state.lights;if(q===!0&&(J===!0||O!==A)){const Dn=O===A&&ct.id===T;K.setState(ct,O,Dn)}let Me=!1;ct.version===$t.__version?($t.needsLights&&$t.lightsStateVersion!==_n.state.version||$t.outputColorSpace!==Ht||it.isBatchedMesh&&$t.batching===!1||!it.isBatchedMesh&&$t.batching===!0||it.isBatchedMesh&&$t.batchingColor===!0&&it.colorTexture===null||it.isBatchedMesh&&$t.batchingColor===!1&&it.colorTexture!==null||it.isInstancedMesh&&$t.instancing===!1||!it.isInstancedMesh&&$t.instancing===!0||it.isSkinnedMesh&&$t.skinning===!1||!it.isSkinnedMesh&&$t.skinning===!0||it.isInstancedMesh&&$t.instancingColor===!0&&it.instanceColor===null||it.isInstancedMesh&&$t.instancingColor===!1&&it.instanceColor!==null||it.isInstancedMesh&&$t.instancingMorph===!0&&it.morphTexture===null||it.isInstancedMesh&&$t.instancingMorph===!1&&it.morphTexture!==null||$t.envMap!==kt||ct.fog===!0&&$t.fog!==Et||$t.numClippingPlanes!==void 0&&($t.numClippingPlanes!==K.numPlanes||$t.numIntersection!==K.numIntersection)||$t.vertexAlphas!==te||$t.vertexTangents!==ee||$t.morphTargets!==qt||$t.morphNormals!==de||$t.morphColors!==xe||$t.toneMapping!==qe||$t.morphTargetsCount!==me)&&(Me=!0):(Me=!0,$t.__version=ct.version);let Li=$t.currentProgram;Me===!0&&(Li=ha(ct,et,it));let _o=!1,$n=!1,vr=!1;const Ie=Li.getUniforms(),di=$t.uniforms;if(xt.useProgram(Li.program)&&(_o=!0,$n=!0,vr=!0),ct.id!==T&&(T=ct.id,$n=!0),_o||A!==O){xt.buffers.depth.getReversed()?(j.copy(O.projectionMatrix),o0(j),r0(j),Ie.setValue(V,"projectionMatrix",j)):Ie.setValue(V,"projectionMatrix",O.projectionMatrix),Ie.setValue(V,"viewMatrix",O.matrixWorldInverse);const Hn=Ie.map.cameraPosition;Hn!==void 0&&Hn.setValue(V,ft.setFromMatrixPosition(O.matrixWorld)),Mt.logarithmicDepthBuffer&&Ie.setValue(V,"logDepthBufFC",2/(Math.log(O.far+1)/Math.LN2)),(ct.isMeshPhongMaterial||ct.isMeshToonMaterial||ct.isMeshLambertMaterial||ct.isMeshBasicMaterial||ct.isMeshStandardMaterial||ct.isShaderMaterial)&&Ie.setValue(V,"isOrthographic",O.isOrthographicCamera===!0),A!==O&&(A=O,$n=!0,vr=!0)}if(it.isSkinnedMesh){Ie.setOptional(V,it,"bindMatrix"),Ie.setOptional(V,it,"bindMatrixInverse");const Dn=it.skeleton;Dn&&(Dn.boneTexture===null&&Dn.computeBoneTexture(),Ie.setValue(V,"boneTexture",Dn.boneTexture,W))}it.isBatchedMesh&&(Ie.setOptional(V,it,"batchingTexture"),Ie.setValue(V,"batchingTexture",it._matricesTexture,W),Ie.setOptional(V,it,"batchingIdTexture"),Ie.setValue(V,"batchingIdTexture",it._indirectTexture,W),Ie.setOptional(V,it,"batchingColorTexture"),it._colorsTexture!==null&&Ie.setValue(V,"batchingColorTexture",it._colorsTexture,W));const hi=at.morphAttributes;if((hi.position!==void 0||hi.normal!==void 0||hi.color!==void 0)&&Ot.update(it,at,Li),($n||$t.receiveShadow!==it.receiveShadow)&&($t.receiveShadow=it.receiveShadow,Ie.setValue(V,"receiveShadow",it.receiveShadow)),ct.isMeshGouraudMaterial&&ct.envMap!==null&&(di.envMap.value=kt,di.flipEnvMap.value=kt.isCubeTexture&&kt.isRenderTargetTexture===!1?-1:1),ct.isMeshStandardMaterial&&ct.envMap===null&&et.environment!==null&&(di.envMapIntensity.value=et.environmentIntensity),$n&&(Ie.setValue(V,"toneMappingExposure",M.toneMappingExposure),$t.needsLights&&Nf(di,vr),Et&&ct.fog===!0&&ut.refreshFogUniforms(di,Et),ut.refreshMaterialUniforms(di,ct,R,N,g.state.transmissionRenderTarget[O.id]),vc.upload(V,Gu($t),di,W)),ct.isShaderMaterial&&ct.uniformsNeedUpdate===!0&&(vc.upload(V,Gu($t),di,W),ct.uniformsNeedUpdate=!1),ct.isSpriteMaterial&&Ie.setValue(V,"center",it.center),Ie.setValue(V,"modelViewMatrix",it.modelViewMatrix),Ie.setValue(V,"normalMatrix",it.normalMatrix),Ie.setValue(V,"modelMatrix",it.matrixWorld),ct.isShaderMaterial||ct.isRawShaderMaterial){const Dn=ct.uniformsGroups;for(let Hn=0,Hc=Dn.length;Hn<Hc;Hn++){const Ks=Dn[Hn];Z.update(Ks,Li),Z.bind(Ks,Li)}}return Li}function Nf(O,et){O.ambientLightColor.needsUpdate=et,O.lightProbe.needsUpdate=et,O.directionalLights.needsUpdate=et,O.directionalLightShadows.needsUpdate=et,O.pointLights.needsUpdate=et,O.pointLightShadows.needsUpdate=et,O.spotLights.needsUpdate=et,O.spotLightShadows.needsUpdate=et,O.rectAreaLights.needsUpdate=et,O.hemisphereLights.needsUpdate=et}function Ff(O){return O.isMeshLambertMaterial||O.isMeshToonMaterial||O.isMeshPhongMaterial||O.isMeshStandardMaterial||O.isShadowMaterial||O.isShaderMaterial&&O.lights===!0}this.getActiveCubeFace=function(){return P},this.getActiveMipmapLevel=function(){return U},this.getRenderTarget=function(){return w},this.setRenderTargetTextures=function(O,et,at){Rt.get(O.texture).__webglTexture=et,Rt.get(O.depthTexture).__webglTexture=at;const ct=Rt.get(O);ct.__hasExternalTextures=!0,ct.__autoAllocateDepthBuffer=at===void 0,ct.__autoAllocateDepthBuffer||_t.has("WEBGL_multisampled_render_to_texture")===!0&&(console.warn("THREE.WebGLRenderer: Render-to-texture extension was disabled because an external texture was provided"),ct.__useRenderToTexture=!1)},this.setRenderTargetFramebuffer=function(O,et){const at=Rt.get(O);at.__webglFramebuffer=et,at.__useDefaultFramebuffer=et===void 0};const Gf=V.createFramebuffer();this.setRenderTarget=function(O,et=0,at=0){w=O,P=et,U=at;let ct=!0,it=null,Et=!1,Bt=!1;if(O){const kt=Rt.get(O);if(kt.__useDefaultFramebuffer!==void 0)xt.bindFramebuffer(V.FRAMEBUFFER,null),ct=!1;else if(kt.__webglFramebuffer===void 0)W.setupRenderTarget(O);else if(kt.__hasExternalTextures)W.rebindTextures(O,Rt.get(O.texture).__webglTexture,Rt.get(O.depthTexture).__webglTexture);else if(O.depthBuffer){const qt=O.depthTexture;if(kt.__boundDepthTexture!==qt){if(qt!==null&&Rt.has(qt)&&(O.width!==qt.image.width||O.height!==qt.image.height))throw new Error("WebGLRenderTarget: Attached DepthTexture is initialized to the incorrect size.");W.setupDepthRenderbuffer(O)}}const te=O.texture;(te.isData3DTexture||te.isDataArrayTexture||te.isCompressedArrayTexture)&&(Bt=!0);const ee=Rt.get(O).__webglFramebuffer;O.isWebGLCubeRenderTarget?(Array.isArray(ee[et])?it=ee[et][at]:it=ee[et],Et=!0):O.samples>0&&W.useMultisampledRTT(O)===!1?it=Rt.get(O).__webglMultisampledFramebuffer:Array.isArray(ee)?it=ee[at]:it=ee,b.copy(O.viewport),E.copy(O.scissor),y=O.scissorTest}else b.copy(Y).multiplyScalar(R).floor(),E.copy(H).multiplyScalar(R).floor(),y=k;if(at!==0&&(it=Gf),xt.bindFramebuffer(V.FRAMEBUFFER,it)&&ct&&xt.drawBuffers(O,it),xt.viewport(b),xt.scissor(E),xt.setScissorTest(y),Et){const kt=Rt.get(O.texture);V.framebufferTexture2D(V.FRAMEBUFFER,V.COLOR_ATTACHMENT0,V.TEXTURE_CUBE_MAP_POSITIVE_X+et,kt.__webglTexture,at)}else if(Bt){const kt=Rt.get(O.texture),te=et;V.framebufferTextureLayer(V.FRAMEBUFFER,V.COLOR_ATTACHMENT0,kt.__webglTexture,at,te)}else if(O!==null&&at!==0){const kt=Rt.get(O.texture);V.framebufferTexture2D(V.FRAMEBUFFER,V.COLOR_ATTACHMENT0,V.TEXTURE_2D,kt.__webglTexture,at)}T=-1},this.readRenderTargetPixels=function(O,et,at,ct,it,Et,Bt){if(!(O&&O.isWebGLRenderTarget)){console.error("THREE.WebGLRenderer.readRenderTargetPixels: renderTarget is not THREE.WebGLRenderTarget.");return}let Ht=Rt.get(O).__webglFramebuffer;if(O.isWebGLCubeRenderTarget&&Bt!==void 0&&(Ht=Ht[Bt]),Ht){xt.bindFramebuffer(V.FRAMEBUFFER,Ht);try{const kt=O.texture,te=kt.format,ee=kt.type;if(!Mt.textureFormatReadable(te)){console.error("THREE.WebGLRenderer.readRenderTargetPixels: renderTarget is not in RGBA or implementation defined format.");return}if(!Mt.textureTypeReadable(ee)){console.error("THREE.WebGLRenderer.readRenderTargetPixels: renderTarget is not in UnsignedByteType or implementation defined type.");return}et>=0&&et<=O.width-ct&&at>=0&&at<=O.height-it&&V.readPixels(et,at,ct,it,Lt.convert(te),Lt.convert(ee),Et)}finally{const kt=w!==null?Rt.get(w).__webglFramebuffer:null;xt.bindFramebuffer(V.FRAMEBUFFER,kt)}}},this.readRenderTargetPixelsAsync=async function(O,et,at,ct,it,Et,Bt){if(!(O&&O.isWebGLRenderTarget))throw new Error("THREE.WebGLRenderer.readRenderTargetPixels: renderTarget is not THREE.WebGLRenderTarget.");let Ht=Rt.get(O).__webglFramebuffer;if(O.isWebGLCubeRenderTarget&&Bt!==void 0&&(Ht=Ht[Bt]),Ht){const kt=O.texture,te=kt.format,ee=kt.type;if(!Mt.textureFormatReadable(te))throw new Error("THREE.WebGLRenderer.readRenderTargetPixelsAsync: renderTarget is not in RGBA or implementation defined format.");if(!Mt.textureTypeReadable(ee))throw new Error("THREE.WebGLRenderer.readRenderTargetPixelsAsync: renderTarget is not in UnsignedByteType or implementation defined type.");if(et>=0&&et<=O.width-ct&&at>=0&&at<=O.height-it){xt.bindFramebuffer(V.FRAMEBUFFER,Ht);const qt=V.createBuffer();V.bindBuffer(V.PIXEL_PACK_BUFFER,qt),V.bufferData(V.PIXEL_PACK_BUFFER,Et.byteLength,V.STREAM_READ),V.readPixels(et,at,ct,it,Lt.convert(te),Lt.convert(ee),0);const de=w!==null?Rt.get(w).__webglFramebuffer:null;xt.bindFramebuffer(V.FRAMEBUFFER,de);const xe=V.fenceSync(V.SYNC_GPU_COMMANDS_COMPLETE,0);return V.flush(),await s0(V,xe,4),V.bindBuffer(V.PIXEL_PACK_BUFFER,qt),V.getBufferSubData(V.PIXEL_PACK_BUFFER,0,Et),V.deleteBuffer(qt),V.deleteSync(xe),Et}else throw new Error("THREE.WebGLRenderer.readRenderTargetPixelsAsync: requested read bounds are out of range.")}},this.copyFramebufferToTexture=function(O,et=null,at=0){O.isTexture!==!0&&(qo("WebGLRenderer: copyFramebufferToTexture function signature has changed."),et=arguments[0]||null,O=arguments[1]);const ct=Math.pow(2,-at),it=Math.floor(O.image.width*ct),Et=Math.floor(O.image.height*ct),Bt=et!==null?et.x:0,Ht=et!==null?et.y:0;W.setTexture2D(O,0),V.copyTexSubImage2D(V.TEXTURE_2D,at,0,0,Bt,Ht,it,Et),xt.unbindTexture()};const Of=V.createFramebuffer(),zf=V.createFramebuffer();this.copyTextureToTexture=function(O,et,at=null,ct=null,it=0,Et=null){O.isTexture!==!0&&(qo("WebGLRenderer: copyTextureToTexture function signature has changed."),ct=arguments[0]||null,O=arguments[1],et=arguments[2],Et=arguments[3]||0,at=null),Et===null&&(it!==0?(qo("WebGLRenderer: copyTextureToTexture function signature has changed to support src and dst mipmap levels."),Et=it,it=0):Et=0);let Bt,Ht,kt,te,ee,qt,de,xe,qe;const Oe=O.isCompressedTexture?O.mipmaps[Et]:O.image;if(at!==null)Bt=at.max.x-at.min.x,Ht=at.max.y-at.min.y,kt=at.isBox3?at.max.z-at.min.z:1,te=at.min.x,ee=at.min.y,qt=at.isBox3?at.min.z:0;else{const hi=Math.pow(2,-it);Bt=Math.floor(Oe.width*hi),Ht=Math.floor(Oe.height*hi),O.isDataArrayTexture?kt=Oe.depth:O.isData3DTexture?kt=Math.floor(Oe.depth*hi):kt=1,te=0,ee=0,qt=0}ct!==null?(de=ct.x,xe=ct.y,qe=ct.z):(de=0,xe=0,qe=0);const me=Lt.convert(et.format),$t=Lt.convert(et.type);let _n;et.isData3DTexture?(W.setTexture3D(et,0),_n=V.TEXTURE_3D):et.isDataArrayTexture||et.isCompressedArrayTexture?(W.setTexture2DArray(et,0),_n=V.TEXTURE_2D_ARRAY):(W.setTexture2D(et,0),_n=V.TEXTURE_2D),V.pixelStorei(V.UNPACK_FLIP_Y_WEBGL,et.flipY),V.pixelStorei(V.UNPACK_PREMULTIPLY_ALPHA_WEBGL,et.premultiplyAlpha),V.pixelStorei(V.UNPACK_ALIGNMENT,et.unpackAlignment);const Me=V.getParameter(V.UNPACK_ROW_LENGTH),Li=V.getParameter(V.UNPACK_IMAGE_HEIGHT),_o=V.getParameter(V.UNPACK_SKIP_PIXELS),$n=V.getParameter(V.UNPACK_SKIP_ROWS),vr=V.getParameter(V.UNPACK_SKIP_IMAGES);V.pixelStorei(V.UNPACK_ROW_LENGTH,Oe.width),V.pixelStorei(V.UNPACK_IMAGE_HEIGHT,Oe.height),V.pixelStorei(V.UNPACK_SKIP_PIXELS,te),V.pixelStorei(V.UNPACK_SKIP_ROWS,ee),V.pixelStorei(V.UNPACK_SKIP_IMAGES,qt);const Ie=O.isDataArrayTexture||O.isData3DTexture,di=et.isDataArrayTexture||et.isData3DTexture;if(O.isDepthTexture){const hi=Rt.get(O),Dn=Rt.get(et),Hn=Rt.get(hi.__renderTarget),Hc=Rt.get(Dn.__renderTarget);xt.bindFramebuffer(V.READ_FRAMEBUFFER,Hn.__webglFramebuffer),xt.bindFramebuffer(V.DRAW_FRAMEBUFFER,Hc.__webglFramebuffer);for(let Ks=0;Ks<kt;Ks++)Ie&&(V.framebufferTextureLayer(V.READ_FRAMEBUFFER,V.COLOR_ATTACHMENT0,Rt.get(O).__webglTexture,it,qt+Ks),V.framebufferTextureLayer(V.DRAW_FRAMEBUFFER,V.COLOR_ATTACHMENT0,Rt.get(et).__webglTexture,Et,qe+Ks)),V.blitFramebuffer(te,ee,Bt,Ht,de,xe,Bt,Ht,V.DEPTH_BUFFER_BIT,V.NEAREST);xt.bindFramebuffer(V.READ_FRAMEBUFFER,null),xt.bindFramebuffer(V.DRAW_FRAMEBUFFER,null)}else if(it!==0||O.isRenderTargetTexture||Rt.has(O)){const hi=Rt.get(O),Dn=Rt.get(et);xt.bindFramebuffer(V.READ_FRAMEBUFFER,Of),xt.bindFramebuffer(V.DRAW_FRAMEBUFFER,zf);for(let Hn=0;Hn<kt;Hn++)Ie?V.framebufferTextureLayer(V.READ_FRAMEBUFFER,V.COLOR_ATTACHMENT0,hi.__webglTexture,it,qt+Hn):V.framebufferTexture2D(V.READ_FRAMEBUFFER,V.COLOR_ATTACHMENT0,V.TEXTURE_2D,hi.__webglTexture,it),di?V.framebufferTextureLayer(V.DRAW_FRAMEBUFFER,V.COLOR_ATTACHMENT0,Dn.__webglTexture,Et,qe+Hn):V.framebufferTexture2D(V.DRAW_FRAMEBUFFER,V.COLOR_ATTACHMENT0,V.TEXTURE_2D,Dn.__webglTexture,Et),it!==0?V.blitFramebuffer(te,ee,Bt,Ht,de,xe,Bt,Ht,V.COLOR_BUFFER_BIT,V.NEAREST):di?V.copyTexSubImage3D(_n,Et,de,xe,qe+Hn,te,ee,Bt,Ht):V.copyTexSubImage2D(_n,Et,de,xe,te,ee,Bt,Ht);xt.bindFramebuffer(V.READ_FRAMEBUFFER,null),xt.bindFramebuffer(V.DRAW_FRAMEBUFFER,null)}else di?O.isDataTexture||O.isData3DTexture?V.texSubImage3D(_n,Et,de,xe,qe,Bt,Ht,kt,me,$t,Oe.data):et.isCompressedArrayTexture?V.compressedTexSubImage3D(_n,Et,de,xe,qe,Bt,Ht,kt,me,Oe.data):V.texSubImage3D(_n,Et,de,xe,qe,Bt,Ht,kt,me,$t,Oe):O.isDataTexture?V.texSubImage2D(V.TEXTURE_2D,Et,de,xe,Bt,Ht,me,$t,Oe.data):O.isCompressedTexture?V.compressedTexSubImage2D(V.TEXTURE_2D,Et,de,xe,Oe.width,Oe.height,me,Oe.data):V.texSubImage2D(V.TEXTURE_2D,Et,de,xe,Bt,Ht,me,$t,Oe);V.pixelStorei(V.UNPACK_ROW_LENGTH,Me),V.pixelStorei(V.UNPACK_IMAGE_HEIGHT,Li),V.pixelStorei(V.UNPACK_SKIP_PIXELS,_o),V.pixelStorei(V.UNPACK_SKIP_ROWS,$n),V.pixelStorei(V.UNPACK_SKIP_IMAGES,vr),Et===0&&et.generateMipmaps&&V.generateMipmap(_n),xt.unbindTexture()},this.copyTextureToTexture3D=function(O,et,at=null,ct=null,it=0){return O.isTexture!==!0&&(qo("WebGLRenderer: copyTextureToTexture3D function signature has changed."),at=arguments[0]||null,ct=arguments[1]||null,O=arguments[2],et=arguments[3],it=arguments[4]||0),qo('WebGLRenderer: copyTextureToTexture3D function has been deprecated. Use "copyTextureToTexture" instead.'),this.copyTextureToTexture(O,et,at,ct,it)},this.initRenderTarget=function(O){Rt.get(O).__webglFramebuffer===void 0&&W.setupRenderTarget(O)},this.initTexture=function(O){O.isCubeTexture?W.setTextureCube(O,0):O.isData3DTexture?W.setTexture3D(O,0):O.isDataArrayTexture||O.isCompressedArrayTexture?W.setTexture2DArray(O,0):W.setTexture2D(O,0),xt.unbindTexture()},this.resetState=function(){P=0,U=0,w=null,xt.reset(),jt.reset()},typeof __THREE_DEVTOOLS__<"u"&&__THREE_DEVTOOLS__.dispatchEvent(new CustomEvent("observe",{detail:this}))}get coordinateSystem(){return 2e3}get outputColorSpace(){return this._outputColorSpace}set outputColorSpace(t){this._outputColorSpace=t;const e=this.getContext();e.drawingBufferColorspace=fe._getDrawingBufferColorSpace(t),e.unpackColorSpace=fe._getUnpackColorSpace()}}const _e=.4,ps=.3,ms=.2125,Vi=.015,V_=.032,W_=.042,gf={LIGHT_BLUISH_GRAY:"#A0A5A9",DARK_BLUISH_GRAY:"#6C6E68",WHITE:"#F2F3F2",BLACK:"#1B2128",DARK_RED:"#720E0F",RED:"#C91A09",TAN:"#E4CD9E",DARK_TAN:"#958A73",REDDISH_BROWN:"#582A12",DARK_BROWN:"#352100",DARK_BLUE:"#0A3463",BLUE:"#0055BF",SAND_BLUE:"#6074A1",SAND_GREEN:"#6E8B74",DARK_GREEN:"#184632",LIGHT_NOUGAT:"#F6D7B3",YELLOW:"#F2CD37",ORANGE:"#FE8A18",BRIGHT_GREEN:"#237841",LIGHT_GRAY:"#9BA19D",DARK_GRAY:"#54595C",DARK_TURQUOISE:"#008F9B",MEDIUM_AZURE:"#36AEBF",BRIGHT_LIGHT_ORANGE:"#F8BB3D",DARK_ORANGE:"#A95500",MAGENTA:"#923978"},_f={GUNMETAL:{hex:"#3E4042",metalness:.72,roughness:.26,clearcoat:.2},FLAT_SILVER:{hex:"#8D9196",metalness:.78,roughness:.22,clearcoat:.25},CHROME_SILVER:{hex:"#CFD4D8",metalness:.94,roughness:.1,clearcoat:.35}},Y_={TRANS_CLEAR:{hex:"#E6F0FA",emitHex:"#FFFFFF",opacity:.52,roughness:.05},TRANS_LIGHT_BLUE:{hex:"#62C2EB",emitHex:"#12A8FF",opacity:.78,roughness:.06},TRANS_DARK_BLUE:{hex:"#0B46C8",emitHex:"#1A6BFF",opacity:.8,roughness:.06},TRANS_RED:{hex:"#DF1F26",emitHex:"#FF2020",opacity:.82,roughness:.06},TRANS_BRIGHT_GREEN:{hex:"#35DF58",emitHex:"#1AFF45",opacity:.82,roughness:.06},TRANS_ORANGE:{hex:"#FA7A14",emitHex:"#FF6A00",opacity:.82,roughness:.06},TRANS_YELLOW:{hex:"#F9DA24",emitHex:"#FFD60A",opacity:.8,roughness:.06},TRANS_PINK:{hex:"#F45C96",emitHex:"#FF3888",opacity:.82,roughness:.06},TRANS_BLACK:{hex:"#28303A",emitHex:"#5A6D82",opacity:.74,roughness:.05}},K_={LIGHT_BLUISH_GRAY:10528169,DARK_BLUISH_GRAY:7106152,WHITE:15922162,BLACK:1777960,DARK_RED:7474703,RED:13179401,TAN:14994846,DARK_TAN:9800307,REDDISH_BROWN:5777938,DARK_BROWN:3481856,DARK_BLUE:668771,BLUE:21951,SAND_BLUE:6321313,SAND_GREEN:7244660,DARK_GREEN:1590834,LIGHT_NOUGAT:16177075,YELLOW:15912247,ORANGE:16681496,BRIGHT_GREEN:2324545,LIGHT_GRAY:10199453,DARK_GRAY:5527900,DARK_TURQUOISE:36763,MEDIUM_AZURE:3583679,BRIGHT_LIGHT_ORANGE:16300861,DARK_ORANGE:11097344,MAGENTA:9582968,GUNMETAL:4079682,FLAT_SILVER:9277846,CHROME_SILVER:13620440,TRANS_CLEAR:15134970,TRANS_LIGHT_BLUE:6472427,TRANS_DARK_BLUE:739016,TRANS_RED:14622502,TRANS_BRIGHT_GREEN:3530584,TRANS_ORANGE:16415252,TRANS_YELLOW:16374308,TRANS_PINK:16014486,TRANS_BLACK:2633786};function vf(i){return i in gf}function X_(i){return i in _f}function Le(i){return K_[i]}class ne{positions=[];normals=[];uvs=[];colors=[];pushTri(t,e,n,s,o,a,r,c,l,u,d,f,h=0,p=0,_=1,m=0,g=1,S=1,x,M,I,P,U,w,T,A,b){let E=0,y=1,v=0;if(x===void 0){const C=s-t,G=o-e,N=a-n,R=r-t,L=c-e,F=l-n;E=G*F-N*L,y=N*R-C*F,v=C*L-G*R;const Y=Math.hypot(E,y,v)||1;E/=Y,y/=Y,v/=Y}this.positions.push(t,e,n,s,o,a,r,c,l),this.normals.push(x??E,M??y,I??v,P??E,U??y,w??v,T??E,A??y,b??v),this.uvs.push(h,p,_,m,g,S),this.colors.push(u,d,f,u,d,f,u,d,f)}pushQuad(t,e,n,s,o,a,r,c,l,u,d,f,h,p,_,m=0,g=0,S=1,x=0,M=1,I=1,P=0,U=1){this.pushTri(t,e,n,s,o,a,r,c,l,h,p,_,m,g,S,x,M,I),this.pushTri(t,e,n,r,c,l,u,d,f,h,p,_,m,g,M,I,P,U)}pushGradQuad(t,e,n,s,o,a,r,c,l,u,d,f,h,p,_=0,m=0,g=1,S=0,x=1,M=1,I=0,P=1){const U=s-t,w=o-e,T=a-n,A=r-t,b=c-e,E=l-n;let y=w*E-T*b,v=T*A-U*E,C=U*b-w*A;const G=Math.hypot(y,v,C)||1;y/=G,v/=G,C/=G,this.positions.push(t,e,n,s,o,a,r,c,l),this.normals.push(y,v,C,y,v,C,y,v,C),this.uvs.push(_,m,g,S,x,M),this.colors.push(h,h,h,h,h,h,p,p,p),this.positions.push(t,e,n,r,c,l,u,d,f),this.normals.push(y,v,C,y,v,C,y,v,C),this.uvs.push(_,m,x,M,I,P),this.colors.push(h,h,h,p,p,p,p,p,p)}appendTransformed(t,e,n=1){const s=e.elements,a=new ie().getNormalMatrix(e).elements,r=t.positions,c=t.normals,l=t.uvs,u=t.colors;for(let d=0;d<r.length;d+=3){const f=r[d],h=r[d+1],p=r[d+2];this.positions.push(s[0]*f+s[4]*h+s[8]*p+s[12],s[1]*f+s[5]*h+s[9]*p+s[13],s[2]*f+s[6]*h+s[10]*p+s[14]);const _=c[d],m=c[d+1],g=c[d+2],S=a[0]*_+a[3]*m+a[6]*g,x=a[1]*_+a[4]*m+a[7]*g,M=a[2]*_+a[5]*m+a[8]*g,I=Math.hypot(S,x,M)||1;this.normals.push(S/I,x/I,M/I),this.colors.push(Math.min(1,u[d]*n),Math.min(1,u[d+1]*n),Math.min(1,u[d+2]*n))}for(let d=0;d<l.length;d++)this.uvs.push(l[d])}computeLocalBox(t=new cn){t.makeEmpty();const e=this.positions;for(let n=0;n<e.length;n+=3){const s=e[n],o=e[n+1],a=e[n+2];s<t.min.x&&(t.min.x=s),o<t.min.y&&(t.min.y=o),a<t.min.z&&(t.min.z=a),s>t.max.x&&(t.max.x=s),o>t.max.y&&(t.max.y=o),a>t.max.z&&(t.max.z=a)}return t}toBufferGeometry(t=!0){const e=new dn;return e.setAttribute("position",new pe(this.positions,3)),e.setAttribute("normal",new pe(this.normals,3)),e.setAttribute("uv",new pe(this.uvs,2)),t&&e.setAttribute("color",new pe(this.colors,3)),e.computeBoundingSphere(),e.computeBoundingBox(),e}}function Jr(i,t,e,n,s=8,o=1,a=ps,r=ms,c=W_){const l=e-.004,u=e+Math.max(r-c,r*.65),d=e+r,f=Math.max(a-c,a*.72),h=o*.7,p=o*.97,_=Math.min(1,o*1.03);for(let m=0;m<s;m++){const g=m/s*Math.PI*2,S=(m+1)/s*Math.PI*2,x=Math.cos(g),M=-Math.sin(g),I=Math.cos(S),P=-Math.sin(S),U=t+a*x,w=n+a*M,T=t+a*I,A=n+a*P,b=t+f*x,E=n+f*M,y=t+f*I,v=n+f*P;i.positions.push(U,l,w,T,l,A,T,u,A),i.normals.push(x,0,M,I,0,P,I,0,P),i.uvs.push(m/s,0,(m+1)/s,0,(m+1)/s,.75),i.colors.push(h,h,h,h,h,h,p,p,p),i.positions.push(U,l,w,T,u,A,U,u,w),i.normals.push(x,0,M,I,0,P,x,0,M),i.uvs.push(m/s,0,(m+1)/s,.75,m/s,.75),i.colors.push(h,h,h,p,p,p,p,p,p);const C=.7071;i.pushTri(U,u,w,T,u,A,y,d,v,_,_,_,0,0,1,0,1,1,x*C,C,M*C,I*C,C,P*C,I*C,C,P*C),i.pushTri(U,u,w,y,d,v,b,d,E,_,_,_,0,0,1,1,0,1,x*C,C,M*C,I*C,C,P*C,x*C,C,M*C),i.pushTri(t,d,n,b,d,E,y,d,v,_,_,_,.5,.5,.5+.5*x,.5+.5*M,.5+.5*I,.5+.5*P,0,1,0,0,1,0,0,1,0)}}function sr(i,t,e,n,s=1,o=!0,a=Vi){const r=Math.max(.05,t*.5-a),c=Math.max(.05,e*.5-a),l=0,u=n,d=o?Math.min(V_,r*.25,c*.25,n*.22):0,f=u-d,h=r-d,p=c-d,_=s*.78,m=s*.96,g=s*.76,S=Math.min(1,s*1.02);if(i.pushQuad(-r,l,-c,r,l,-c,r,l,c,-r,l,c,g,g,g),i.pushGradQuad(-r,l,c,r,l,c,r,f,c,-r,f,c,_,m),i.pushGradQuad(r,l,-c,-r,l,-c,-r,f,-c,r,f,-c,_,m),i.pushGradQuad(r,l,c,r,l,-c,r,f,-c,r,f,c,_,m),i.pushGradQuad(-r,l,-c,-r,l,c,-r,f,c,-r,f,-c,_,m),i.pushQuad(-h,u,p,h,u,p,h,u,-p,-h,u,-p,S,S,S),d>0){const x=Math.min(1,s*1.04);i.pushQuad(-r,f,c,r,f,c,h,u,p,-h,u,p,x,x,x),i.pushQuad(r,f,-c,-r,f,-c,-h,u,-p,h,u,-p,x,x,x),i.pushQuad(r,f,c,r,f,-c,h,u,-p,h,u,p,x,x,x),i.pushQuad(-r,f,-c,-r,f,c,-h,u,p,-h,u,-p,x,x,x)}}function xf(i,t,e,n,s=!1,o=1,a=1){const r=Math.max(.05,t*.5-Vi),c=Math.max(.05,e*.5-Vi),l=Math.min(n*.28,_e*.55),u=c-Math.min(a,e*.55),d=o*.92,f=o*.99,h=Math.min(1,o*1.02),p=o*.84;if(!s)i.pushQuad(-r,0,-c,r,0,-c,r,0,c,-r,0,c,p,p,p),i.pushQuad(-r,0,c,r,0,c,r,n,c,-r,n,c,d,d,d),i.pushQuad(r,0,-c,-r,0,-c,-r,l,-c,r,l,-c,d,d,d),i.pushQuad(-r,n,c,r,n,c,r,n,u,-r,n,u,h,h,h),i.pushQuad(-r,n,u,r,n,u,r,l,-c,-r,l,-c,f,f,f),i.pushQuad(r,0,c,r,0,u,r,n,u,r,n,c,d,d,d),i.pushQuad(r,0,u,r,0,-c,r,l,-c,r,n,u,d,d,d),i.pushQuad(-r,0,u,-r,0,c,-r,n,c,-r,n,u,d,d,d),i.pushQuad(-r,0,-c,-r,0,u,-r,n,u,-r,l,-c,d,d,d);else{const _=n-l;i.pushQuad(-r,n,c,r,n,c,r,n,-c,-r,n,-c,h,h,h),i.pushQuad(-r,0,c,r,0,c,r,n,c,-r,n,c,d,d,d),i.pushQuad(r,_,-c,-r,_,-c,-r,n,-c,r,n,-c,d,d,d),i.pushQuad(-r,0,u,r,0,u,r,0,c,-r,0,c,p,p,p),i.pushQuad(-r,_,-c,r,_,-c,r,0,u,-r,0,u,f,f,f),i.pushQuad(r,0,c,r,0,u,r,n,u,r,n,c,d,d,d),i.pushQuad(r,0,u,r,_,-c,r,n,-c,r,n,u,d,d,d),i.pushQuad(-r,0,u,-r,0,c,-r,n,c,-r,n,u,d,d,d),i.pushQuad(-r,_,-c,-r,0,u,-r,n,u,-r,n,-c,d,d,d)}}function q_(i,t,e,n,s=6,o=1,a=!1){const r=Math.max(.05,t*.5-Vi),c=Math.max(.05,e*.5-Vi),l=Math.min(n*.25,_e*.72),u=o*.93,d=Math.min(1,o*1.02),f=o*.85,h=[],p=[];for(let _=0;_<=s;_++){const m=_/s,g=c-m*(c*2),S=Math.sqrt(Math.max(0,1-m*m)),x=l+(n-l)*S;h.push(g),p.push(x)}if(a){const _=p.map(m=>n-m);i.pushQuad(-r,n,c,r,n,c,r,n,-c,-r,n,-c,d,d,d),i.pushQuad(-r,0,c,r,0,c,r,n,c,-r,n,c,u,u,u),i.pushQuad(r,n-l,-c,-r,n-l,-c,-r,n,-c,r,n,-c,u,u,u);for(let m=0;m<s;m++){const g=h[m],S=_[m],x=h[m+1],M=_[m+1];i.pushQuad(-r,M,x,r,M,x,r,S,g,-r,S,g,f,f,f),i.pushQuad(r,S,g,r,M,x,r,n,x,r,n,g,u,u,u),i.pushQuad(-r,M,x,-r,S,g,-r,n,g,-r,n,x,u,u,u)}}else{i.pushQuad(-r,0,-c,r,0,-c,r,0,c,-r,0,c,f,f,f),i.pushQuad(-r,0,c,r,0,c,r,n,c,-r,n,c,u,u,u),i.pushQuad(r,0,-c,-r,0,-c,-r,l,-c,r,l,-c,u,u,u);for(let _=0;_<s;_++){const m=h[_],g=p[_],S=h[_+1],x=p[_+1],M=_/s,I=(_+1)/s,P=_===0?-1:h[Math.min(s,_+1)]-h[Math.max(0,_-1)],U=_===0?0:p[Math.min(s,_+1)]-p[Math.max(0,_-1)],w=Math.hypot(P,U)||1,T=-P/w,A=U/w,b=_+1===s?h[s]-h[s-1]:h[_+2]-h[_],E=_+1===s?p[s]-p[s-1]:p[_+2]-p[_],y=Math.hypot(b,E)||1,v=-b/y,C=E/y;i.pushTri(-r,g,m,r,g,m,r,x,S,d,d,d,0,M,1,M,1,I,0,T,A,0,T,A,0,v,C),i.pushTri(-r,g,m,r,x,S,-r,x,S,d,d,d,0,M,1,I,0,I,0,T,A,0,v,C,0,v,C),i.pushQuad(r,0,m,r,0,S,r,x,S,r,g,m,u,u,u),i.pushQuad(-r,0,S,-r,0,m,-r,g,m,-r,x,S,u,u,u)}}}function $_(i,t,e,n,s,o,a=0,r=1){const c=Math.max(.05,t*.5-Vi),l=Math.max(.04,e*.5-Vi),u=Math.max(.05,o*.5-Vi),d=0,f=Math.max(.05,n),h=a,p=a+Math.max(.04,s),_=Math.min(1,r*1.02),m=r*.93,g=r*.85;i.pushQuad(-c,f,u,c,f,u,l,p,-u,-l,p,-u,_,_,_),i.pushQuad(-l,h,-u,l,h,-u,c,d,u,-c,d,u,g,g,g),i.pushQuad(-c,d,u,c,d,u,c,f,u,-c,f,u,m,m,m),i.pushQuad(l,h,-u,-l,h,-u,-l,p,-u,l,p,-u,m,m,m),i.pushQuad(c,d,u,l,h,-u,l,p,-u,c,f,u,m,m,m),i.pushQuad(-l,h,-u,-c,d,u,-c,f,u,-l,p,-u,m,m,m)}function Z_(i,t,e,n,s,o,a=2,r=14,c=1){const l=Math.max(.1,s*.16),u=Math.max(.08,s-l),d=o*.62,f=u*.88,h=new Nt().makeRotationX(Math.PI*.5),p=new ne;ys(p,n,s,o,r,c,!1,!0);for(let S=0;S<a;S++){const M=(S+.35)/Math.max(1,a)*o*.72,I=n+(s-n)*(M/o),P=new ne;ys(P,I+.08,I+.08,Math.min(.28,o*.12),r,c*.94,!0,!0),p.appendTransformed(P,new Nt().makeTranslation(0,M,0),1)}i.appendTransformed(p,h,1);const _=new ne;for(let S=0;S<r;S++){const x=S/r*Math.PI*2,M=(S+1)/r*Math.PI*2,I=Math.cos(x),P=-Math.sin(x),U=Math.cos(M),w=-Math.sin(M);_.pushQuad(u*I,o,u*P,s*I,o,s*P,s*U,o,s*w,u*U,o,u*w,.85,.85,.85),_.pushQuad(u*U,o,u*w,f*U,d,f*w,f*I,d,f*P,u*I,o,u*P,.55,.55,.55)}t.appendTransformed(_,h,1);const m=new ne,g=Math.min(o*.86,d+o*.2);for(let S=0;S<r;S++){const x=S/r*Math.PI*2,M=(S+1)/r*Math.PI*2,I=Math.cos(x),P=-Math.sin(x),U=Math.cos(M),w=-Math.sin(M);m.pushTri(0,g,0,f*I,d,f*P,f*U,d,f*w,1,1,1,.5,.5,.5+.5*I,.5+.5*P,.5+.5*U,.5+.5*w)}e.appendTransformed(m,h,1)}function Q_(i,t,e,n,s,o,a=6,r=16,c=1){const l=Math.max(.11,s*.16),u=Math.max(.1,s-l),d=u*.84,f=o*.2,h=new Nt().makeRotationX(-Math.PI*.5),p=new ne;ys(p,n,s,o,r,c,!1,!0);const _=new ne;ys(_,s+.05,s*.98,Math.min(.28,o*.16),r,c*.95,!1,!1),p.appendTransformed(_,new Nt().makeTranslation(0,o*.84,0),1),i.appendTransformed(p,h,1);const m=new ne;for(let M=0;M<r;M++){const I=M/r*Math.PI*2,P=(M+1)/r*Math.PI*2,U=Math.cos(I),w=-Math.sin(I),T=Math.cos(P),A=-Math.sin(P);m.pushQuad(u*U,o,u*w,s*U,o,s*w,s*T,o,s*A,u*T,o,u*A,.78,.78,.78),m.pushGradQuad(u*T,o,u*A,d*T,f,d*A,d*U,f,d*w,u*U,o,u*w,.55,.22,.22,.55),m.pushTri(0,f,0,d*U,f,d*w,d*T,f,d*A,.24,.24,.24)}t.appendTransformed(m,h,1);const g=new ne,S=new ne,x=o*.56;if(ys(S,d*.32,d*.08,x,Math.min(10,r),.84,!0,!1),g.appendTransformed(S,new Nt().makeTranslation(0,f,0),1),a>0){const M=d*.72,I=Math.max(.06,d*.09),P=o*.3;for(let U=0;U<a;U++){const w=U/a*Math.PI*2,T=new ne;sr(T,M,I,P,.74,!1,0);const A=new Nt().makeTranslation(0,f+o*.08,0).multiply(new Nt().makeRotationY(w)).multiply(new Nt().makeTranslation(d*.56,0,0));g.appendTransformed(T,A,1)}}e.appendTransformed(g,h,1)}function j_(i,t,e,n,s,o,a,r=.24,c=1){const l=Math.max(.3,e*.5),u=Math.max(.25,n*.5),d=Math.max(.4,a*.5),f=d*.72,h=-d*.12,p=l*.68,_=u*.74,m=.04;i.pushQuad(-(_-m),s,h,_-m,s,h,u-m,o,-d+m,-(u-m),o,-d+m,c,c,c,0,0,1,0,1,1,0,1),i.pushQuad(-(p-m),s,f,p-m,s,f,_-m,s,h,-(_-m),s,h,c,c,c,0,0,1,0,1,1,0,1),i.pushQuad(l-m,0,d-m,u-m,o,-d+m,_-m,s,h,p-m,s,f,c*.96,c*.96,c*.96,0,0,1,0,1,1,0,1),i.pushQuad(-(u-m),o,-d+m,-(l-m),0,d-m,-(p-m),s,f,-(_-m),s,h,c*.96,c*.96,c*.96,0,0,1,0,1,1,0,1),t.pushQuad(-l,0,d,l,0,d,p,s,f,-p,s,f,c*.94,c*.94,c*.94),t.pushQuad(-u,0,-d,u,0,-d,l,0,d,-l,0,d,c*.85,c*.85,c*.85);const g=(S,x,M,I,P,U,w=r*.5)=>{const T=I-S,A=P-x,b=U-M,E=Math.hypot(T,A,b);if(E<.02)return;const y=new D(T,A,b).divideScalar(E),v=new Re().setFromUnitVectors(new D(0,1,0),y),C=new D((S+I)*.5,(x+P)*.5,(M+U)*.5),G=new Nt().compose(C,v,new D(1,1,1)),N=new ne;sr(N,w*2,w*2,E+w*.8,c,!1,0),N.positions.forEach((R,L)=>{L%3===1&&(N.positions[L]-=(E+w*.8)*.5)}),t.appendTransformed(N,G,1)};g(-u,o,-d,-_,s,h),g(u,o,-d,_,s,h),g(-_,s,h,_,s,h),g(-p,s,f,p,s,f),g(-_,s,h,-p,s,f),g(_,s,h,p,s,f),g(-l,0,d,-p,s,f),g(l,0,d,p,s,f),g(-u,o,-d,u,o,-d),g(-l,0,d,-u,o,-d),g(l,0,d,u,o,-d)}function J_(i,t,e,n,s,o=1,a=1){const r=Math.max(.05,t*.5-Vi),c=Math.max(.05,e*.5-Vi),l=Math.min(t,Math.max(.15,o));let u=-r,d=r;if(s==="L")u=r-l;else if(s==="R")d=-r+l;else{const f=Math.max(.06,l*.5-Vi);u=-f,d=f}Mf(i,[[-r,c],[r,c],[d,-c],[u,-c]],n,a)}function Mf(i,t,e,n=1){const s=t.length;if(s<3)return;let o=0;for(let x=0;x<s;x++){const[M,I]=t[x],[P,U]=t[(x+1)%s];o+=M*-U-P*-I}const a=o>=0?t:[...t].reverse();let r=0,c=0,l=1/0,u=-1/0,d=1/0,f=-1/0;for(const[x,M]of a)r+=x,c+=M,x<l&&(l=x),x>u&&(u=x),M<d&&(d=M),M>f&&(f=M);r/=s,c/=s;const h=Math.max(.01,u-l),p=Math.max(.01,f-d),_=Math.min(1,n*1.02),m=n*.94,g=n*.8,S=n*.96;for(let x=0;x<s;x++){const[M,I]=a[x],[P,U]=a[(x+1)%s];i.pushTri(r,e,c,M,e,I,P,e,U,_,_,_,(r-l)/h,(c-d)/p,(M-l)/h,(I-d)/p,(P-l)/h,(U-d)/p,0,1,0,0,1,0,0,1,0),i.pushTri(r,0,c,P,0,U,M,0,I,m,m,m,(r-l)/h,(c-d)/p,(P-l)/h,(U-d)/p,(M-l)/h,(I-d)/p,0,-1,0,0,-1,0,0,-1,0),i.pushGradQuad(M,0,I,P,0,U,P,e,U,M,e,I,g,S)}}function ys(i,t,e,n,s=16,o=1,a=!0,r=!0){const c=o*.96,l=Math.min(1,o*1.02),u=o*.86,d=t-e,f=Math.hypot(n,d)||1,h=d/f,p=n/f;for(let _=0;_<s;_++){const m=_/s*Math.PI*2,g=(_+1)/s*Math.PI*2,S=Math.cos(m),x=-Math.sin(m),M=Math.cos(g),I=-Math.sin(g),P=t*S,U=t*x,w=t*M,T=t*I,A=e*S,b=e*x,E=e*M,y=e*I,v=_/s,C=(_+1)/s;i.pushTri(P,0,U,w,0,T,E,n,y,c,c,c,v,0,C,0,C,1,S*p,h,x*p,M*p,h,I*p,M*p,h,I*p),e>.001&&i.pushTri(P,0,U,E,n,y,A,n,b,c,c,c,v,0,C,1,v,1,S*p,h,x*p,M*p,h,I*p,S*p,h,x*p),a&&e>.001&&i.pushTri(0,n,0,A,n,b,E,n,y,l,l,l,.5,.5,.5+.48*S,.5+.48*x,.5+.48*M,.5+.48*I,0,1,0,0,1,0,0,1,0),r&&t>.001&&i.pushTri(0,0,0,w,0,T,P,0,U,u,u,u,.5,.5,.5+.48*M,.5+.48*I,.5+.48*S,.5+.48*x,0,-1,0,0,-1,0,0,-1,0)}}function bu(i,t,e,n=16,s=6,o=1,a=!1){const r=a?-Math.PI*.5:0,c=Math.PI*.5,l=a?s*2:s;for(let u=0;u<l;u++){const d=r+u/l*(c-r),f=r+(u+1)/l*(c-r),h=Math.sin(d)*e,p=Math.sin(f)*e,_=Math.cos(d)*t,m=Math.cos(f)*t,g=1-u/l,S=1-(u+1)/l;for(let x=0;x<n;x++){const M=x/n*Math.PI*2,I=(x+1)/n*Math.PI*2,P=Math.cos(M),U=-Math.sin(M),w=Math.cos(I),T=-Math.sin(I),A=x/n,b=(x+1)/n,E=_*P,y=_*U,v=_*w,C=_*T,G=m*w,N=m*T,R=m*P,L=m*U,F=Math.cos(d)*P,Y=Math.sin(d),H=Math.cos(d)*U,k=Math.cos(d)*w,z=Math.sin(d),q=Math.cos(d)*T,J=Math.cos(f)*w,j=Math.sin(f),rt=Math.cos(f)*T,ft=Math.cos(f)*P,vt=Math.sin(f),dt=Math.cos(f)*U;_>5e-4&&i.pushTri(E,h,y,v,h,C,G,p,N,o,o,o,A,g,b,g,b,S,F,Y,H,k,z,q,J,j,rt),m>5e-4&&i.pushTri(E,h,y,G,p,N,R,p,L,o,o,o,A,g,b,S,A,S,F,Y,H,J,j,rt,ft,vt,dt)}}}function Sf(i,t,e,n=16,s=1){const o=t*.55,a=t*.22,r=e*.38,c=e,l=Math.max(.08,e*.22);for(let u=0;u<n;u++){const d=u/n*Math.PI*2,f=(u+1)/n*Math.PI*2,h=Math.cos(d),p=-Math.sin(d),_=Math.cos(f),m=-Math.sin(f);i.pushTri(0,l,0,a*h,l,a*p,a*_,l,a*m,s*.96,s*.96,s*.96),i.pushQuad(a*h,l,a*p,o*h,r,o*p,o*_,r,o*m,a*_,l,a*m,s,s,s),i.pushQuad(o*h,r,o*p,t*h,c,t*p,t*_,c,t*m,o*_,r,o*m,s*1.02,s*1.02,s*1.02),i.pushTri(0,0,0,o*_,Math.max(0,r-l),o*m,o*h,Math.max(0,r-l),o*p,s*.88,s*.88,s*.88),i.pushQuad(o*_,Math.max(0,r-l),o*m,t*_,Math.max(0,c-l),t*m,t*h,Math.max(0,c-l),t*p,o*h,Math.max(0,r-l),o*p,s*.9,s*.9,s*.9),i.pushQuad(t*h,Math.max(0,c-l),t*p,t*_,Math.max(0,c-l),t*m,t*_,c,t*m,t*h,c,t*p,s*.96,s*.96,s*.96)}}const qd=new Map;function wx(i="1x2"){const t=qd.get(i);if(t)return t;const e=new ne;if(i==="stud_1x1")ys(e,.48,.48,_e,10,1,!0,!0),Jr(e,0,_e,0,8,1);else if(i==="cone_1x1")ys(e,.46,.16,1.15,10,1,!0,!0),Jr(e,0,1.15,0,8,1,.22,.16,.03);else{const s=i==="2x2"||i==="1x2"||i==="plate_1x2"?2:1,o=i==="2x2"?2:1,a=i==="plate_1x2"?_e:_e*3;sr(e,s,o,a,1,!1);for(let r=0;r<s;r++)for(let c=0;c<o;c++){const l=r-(s-1)*.5,u=c-(o-1)*.5;Jr(e,l,a,u,7,1)}}const n=e.toBufferGeometry(!1);return n.center(),qd.set(i,n),n}const ta={name:"CopyShader",uniforms:{tDiffuse:{value:null},opacity:{value:1}},vertexShader:`

		varying vec2 vUv;

		void main() {

			vUv = uv;
			gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );

		}`,fragmentShader:`

		uniform float opacity;

		uniform sampler2D tDiffuse;

		varying vec2 vUv;

		void main() {

			vec4 texel = texture2D( tDiffuse, vUv );
			gl_FragColor = opacity * texel;


		}`};class mo{constructor(){this.isPass=!0,this.enabled=!0,this.needsSwap=!0,this.clear=!1,this.renderToScreen=!1}setSize(){}render(){console.error("THREE.Pass: .render() must be implemented in derived pass.")}dispose(){}}const t2=new Au(-1,1,1,-1,0,1);class e2 extends dn{constructor(){super(),this.setAttribute("position",new pe([-1,3,0,-1,-1,0,3,-1,0],3)),this.setAttribute("uv",new pe([0,2,0,0,2,0],2))}}const n2=new e2;class Fc{constructor(t){this._mesh=new ve(n2,t)}dispose(){this._mesh.geometry.dispose()}render(t){t.render(this._mesh,t2)}get material(){return this._mesh.material}set material(t){this._mesh.material=t}}class i2 extends mo{constructor(t,e){super(),this.textureID=e!==void 0?e:"tDiffuse",t instanceof Fe?(this.uniforms=t.uniforms,this.material=t):t&&(this.uniforms=ns.clone(t.uniforms),this.material=new Fe({name:t.name!==void 0?t.name:"unspecified",defines:Object.assign({},t.defines),uniforms:this.uniforms,vertexShader:t.vertexShader,fragmentShader:t.fragmentShader})),this.fsQuad=new Fc(this.material)}render(t,e,n){this.uniforms[this.textureID]&&(this.uniforms[this.textureID].value=n.texture),this.fsQuad.material=this.material,this.renderToScreen?(t.setRenderTarget(null),this.fsQuad.render(t)):(t.setRenderTarget(e),this.clear&&t.clear(t.autoClearColor,t.autoClearDepth,t.autoClearStencil),this.fsQuad.render(t))}dispose(){this.material.dispose(),this.fsQuad.dispose()}}class $d extends mo{constructor(t,e){super(),this.scene=t,this.camera=e,this.clear=!0,this.needsSwap=!1,this.inverse=!1}render(t,e,n){const s=t.getContext(),o=t.state;o.buffers.color.setMask(!1),o.buffers.depth.setMask(!1),o.buffers.color.setLocked(!0),o.buffers.depth.setLocked(!0);let a,r;this.inverse?(a=0,r=1):(a=1,r=0),o.buffers.stencil.setTest(!0),o.buffers.stencil.setOp(s.REPLACE,s.REPLACE,s.REPLACE),o.buffers.stencil.setFunc(s.ALWAYS,a,4294967295),o.buffers.stencil.setClear(r),o.buffers.stencil.setLocked(!0),t.setRenderTarget(n),this.clear&&t.clear(),t.render(this.scene,this.camera),t.setRenderTarget(e),this.clear&&t.clear(),t.render(this.scene,this.camera),o.buffers.color.setLocked(!1),o.buffers.depth.setLocked(!1),o.buffers.color.setMask(!0),o.buffers.depth.setMask(!0),o.buffers.stencil.setLocked(!1),o.buffers.stencil.setFunc(s.EQUAL,1,4294967295),o.buffers.stencil.setOp(s.KEEP,s.KEEP,s.KEEP),o.buffers.stencil.setLocked(!0)}}class s2 extends mo{constructor(){super(),this.needsSwap=!1}render(t){t.state.buffers.stencil.setLocked(!1),t.state.buffers.stencil.setTest(!1)}}class Lx{constructor(t,e){if(this.renderer=t,this._pixelRatio=t.getPixelRatio(),e===void 0){const n=t.getSize(new bt);this._width=n.width,this._height=n.height,e=new li(this._width*this._pixelRatio,this._height*this._pixelRatio,{type:1016}),e.texture.name="EffectComposer.rt1"}else this._width=e.width,this._height=e.height;this.renderTarget1=e,this.renderTarget2=e.clone(),this.renderTarget2.texture.name="EffectComposer.rt2",this.writeBuffer=this.renderTarget1,this.readBuffer=this.renderTarget2,this.renderToScreen=!0,this.passes=[],this.copyPass=new i2(ta),this.copyPass.material.blending=0,this.clock=new rp}swapBuffers(){const t=this.readBuffer;this.readBuffer=this.writeBuffer,this.writeBuffer=t}addPass(t){this.passes.push(t),t.setSize(this._width*this._pixelRatio,this._height*this._pixelRatio)}insertPass(t,e){this.passes.splice(e,0,t),t.setSize(this._width*this._pixelRatio,this._height*this._pixelRatio)}removePass(t){const e=this.passes.indexOf(t);e!==-1&&this.passes.splice(e,1)}isLastEnabledPass(t){for(let e=t+1;e<this.passes.length;e++)if(this.passes[e].enabled)return!1;return!0}render(t){t===void 0&&(t=this.clock.getDelta());const e=this.renderer.getRenderTarget();let n=!1;for(let s=0,o=this.passes.length;s<o;s++){const a=this.passes[s];if(a.enabled!==!1){if(a.renderToScreen=this.renderToScreen&&this.isLastEnabledPass(s),a.render(this.renderer,this.writeBuffer,this.readBuffer,t,n),a.needsSwap){if(n){const r=this.renderer.getContext(),c=this.renderer.state.buffers.stencil;c.setFunc(r.NOTEQUAL,1,4294967295),this.copyPass.render(this.renderer,this.writeBuffer,this.readBuffer,t),c.setFunc(r.EQUAL,1,4294967295)}this.swapBuffers()}$d!==void 0&&(a instanceof $d?n=!0:a instanceof s2&&(n=!1))}}this.renderer.setRenderTarget(e)}reset(t){if(t===void 0){const e=this.renderer.getSize(new bt);this._pixelRatio=this.renderer.getPixelRatio(),this._width=e.width,this._height=e.height,t=this.renderTarget1.clone(),t.setSize(this._width*this._pixelRatio,this._height*this._pixelRatio)}this.renderTarget1.dispose(),this.renderTarget2.dispose(),this.renderTarget1=t,this.renderTarget2=t.clone(),this.writeBuffer=this.renderTarget1,this.readBuffer=this.renderTarget2}setSize(t,e){this._width=t,this._height=e;const n=this._width*this._pixelRatio,s=this._height*this._pixelRatio;this.renderTarget1.setSize(n,s),this.renderTarget2.setSize(n,s);for(let o=0;o<this.passes.length;o++)this.passes[o].setSize(n,s)}setPixelRatio(t){this._pixelRatio=t,this.setSize(this._width,this._height)}dispose(){this.renderTarget1.dispose(),this.renderTarget2.dispose(),this.copyPass.dispose()}}class Px extends mo{constructor(t,e,n=null,s=null,o=null){super(),this.scene=t,this.camera=e,this.overrideMaterial=n,this.clearColor=s,this.clearAlpha=o,this.clear=!0,this.clearDepth=!1,this.needsSwap=!1,this._oldClearColor=new zt}render(t,e,n){const s=t.autoClear;t.autoClear=!1;let o,a;this.overrideMaterial!==null&&(a=this.scene.overrideMaterial,this.scene.overrideMaterial=this.overrideMaterial),this.clearColor!==null&&(t.getClearColor(this._oldClearColor),t.setClearColor(this.clearColor,t.getClearAlpha())),this.clearAlpha!==null&&(o=t.getClearAlpha(),t.setClearAlpha(this.clearAlpha)),this.clearDepth==!0&&t.clearDepth(),t.setRenderTarget(this.renderToScreen?null:n),this.clear===!0&&t.clear(t.autoClearColor,t.autoClearDepth,t.autoClearStencil),t.render(this.scene,this.camera),this.clearColor!==null&&t.setClearColor(this._oldClearColor),this.clearAlpha!==null&&t.setClearAlpha(o),this.overrideMaterial!==null&&(this.scene.overrideMaterial=a),t.autoClear=s}}const ka={defines:{PERSPECTIVE_CAMERA:1,SAMPLES:16,NORMAL_VECTOR_TYPE:1,DEPTH_SWIZZLING:"x",SCREEN_SPACE_RADIUS:0,SCREEN_SPACE_RADIUS_SCALE:100,SCENE_CLIP_BOX:0},uniforms:{tNormal:{value:null},tDepth:{value:null},tNoise:{value:null},resolution:{value:new bt},cameraNear:{value:null},cameraFar:{value:null},cameraProjectionMatrix:{value:new Nt},cameraProjectionMatrixInverse:{value:new Nt},cameraWorldMatrix:{value:new Nt},radius:{value:.25},distanceExponent:{value:1},thickness:{value:1},distanceFallOff:{value:1},scale:{value:1},sceneBoxMin:{value:new D(-1,-1,-1)},sceneBoxMax:{value:new D(1,1,1)}},vertexShader:`

		varying vec2 vUv;

		void main() {
			vUv = uv;
			gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
		}`,fragmentShader:`
		varying vec2 vUv;
		uniform highp sampler2D tNormal;
		uniform highp sampler2D tDepth;
		uniform sampler2D tNoise;
		uniform vec2 resolution;
		uniform float cameraNear;
		uniform float cameraFar;
		uniform mat4 cameraProjectionMatrix;
		uniform mat4 cameraProjectionMatrixInverse;		
		uniform mat4 cameraWorldMatrix;
		uniform float radius;
		uniform float distanceExponent;
		uniform float thickness;
		uniform float distanceFallOff;
		uniform float scale;
		#if SCENE_CLIP_BOX == 1
			uniform vec3 sceneBoxMin;
			uniform vec3 sceneBoxMax;
		#endif
		
		#include <common>
		#include <packing>

		#ifndef FRAGMENT_OUTPUT
		#define FRAGMENT_OUTPUT vec4(vec3(ao), 1.)
		#endif

		vec3 getViewPosition(const in vec2 screenPosition, const in float depth) {
			vec4 clipSpacePosition = vec4(vec3(screenPosition, depth) * 2.0 - 1.0, 1.0);
			vec4 viewSpacePosition = cameraProjectionMatrixInverse * clipSpacePosition;
			return viewSpacePosition.xyz / viewSpacePosition.w;
		}

		float getDepth(const vec2 uv) {  
			return textureLod(tDepth, uv.xy, 0.0).DEPTH_SWIZZLING;
		}

		float fetchDepth(const ivec2 uv) {   
			return texelFetch(tDepth, uv.xy, 0).DEPTH_SWIZZLING;
		}

		float getViewZ(const in float depth) {
			#if PERSPECTIVE_CAMERA == 1
				return perspectiveDepthToViewZ(depth, cameraNear, cameraFar);
			#else
				return orthographicDepthToViewZ(depth, cameraNear, cameraFar);
			#endif
		}

		vec3 computeNormalFromDepth(const vec2 uv) {
			vec2 size = vec2(textureSize(tDepth, 0));
			ivec2 p = ivec2(uv * size);
			float c0 = fetchDepth(p);
			float l2 = fetchDepth(p - ivec2(2, 0));
			float l1 = fetchDepth(p - ivec2(1, 0));
			float r1 = fetchDepth(p + ivec2(1, 0));
			float r2 = fetchDepth(p + ivec2(2, 0));
			float b2 = fetchDepth(p - ivec2(0, 2));
			float b1 = fetchDepth(p - ivec2(0, 1));
			float t1 = fetchDepth(p + ivec2(0, 1));
			float t2 = fetchDepth(p + ivec2(0, 2));
			float dl = abs((2.0 * l1 - l2) - c0);
			float dr = abs((2.0 * r1 - r2) - c0);
			float db = abs((2.0 * b1 - b2) - c0);
			float dt = abs((2.0 * t1 - t2) - c0);
			vec3 ce = getViewPosition(uv, c0).xyz;
			vec3 dpdx = (dl < dr) ? ce - getViewPosition((uv - vec2(1.0 / size.x, 0.0)), l1).xyz : -ce + getViewPosition((uv + vec2(1.0 / size.x, 0.0)), r1).xyz;
			vec3 dpdy = (db < dt) ? ce - getViewPosition((uv - vec2(0.0, 1.0 / size.y)), b1).xyz : -ce + getViewPosition((uv + vec2(0.0, 1.0 / size.y)), t1).xyz;
			return normalize(cross(dpdx, dpdy));
		}

		vec3 getViewNormal(const vec2 uv) {
			#if NORMAL_VECTOR_TYPE == 2
				return normalize(textureLod(tNormal, uv, 0.).rgb);
			#elif NORMAL_VECTOR_TYPE == 1
				return unpackRGBToNormal(textureLod(tNormal, uv, 0.).rgb);
			#else
				return computeNormalFromDepth(uv);
			#endif
		}

		vec3 getSceneUvAndDepth(vec3 sampleViewPos) {
			vec4 sampleClipPos = cameraProjectionMatrix * vec4(sampleViewPos, 1.);
			vec2 sampleUv = sampleClipPos.xy / sampleClipPos.w * 0.5 + 0.5;
			float sampleSceneDepth = getDepth(sampleUv);
			return vec3(sampleUv, sampleSceneDepth);
		}
		
		void main() {
			float depth = getDepth(vUv.xy);
			if (depth >= 1.0) {
				discard;
				return;
			}
			vec3 viewPos = getViewPosition(vUv, depth);
			vec3 viewNormal = getViewNormal(vUv);

			float radiusToUse = radius;
			float distanceFalloffToUse = thickness;
			#if SCREEN_SPACE_RADIUS == 1
				float radiusScale = getViewPosition(vec2(0.5 + float(SCREEN_SPACE_RADIUS_SCALE) / resolution.x, 0.0), depth).x;
				radiusToUse *= radiusScale;
				distanceFalloffToUse *= radiusScale;
			#endif

			#if SCENE_CLIP_BOX == 1
				vec3 worldPos = (cameraWorldMatrix * vec4(viewPos, 1.0)).xyz;
				float boxDistance = length(max(vec3(0.0), max(sceneBoxMin - worldPos, worldPos - sceneBoxMax)));
				if (boxDistance > radiusToUse) {
					discard;
					return;
				}
			#endif
			
			vec2 noiseResolution = vec2(textureSize(tNoise, 0));
			vec2 noiseUv = vUv * resolution / noiseResolution;
			vec4 noiseTexel = textureLod(tNoise, noiseUv, 0.0);
			vec3 randomVec = noiseTexel.xyz * 2.0 - 1.0;
			vec3 tangent = normalize(vec3(randomVec.xy, 0.));
			vec3 bitangent = vec3(-tangent.y, tangent.x, 0.);
			mat3 kernelMatrix = mat3(tangent, bitangent, vec3(0., 0., 1.));

			const int DIRECTIONS = SAMPLES < 30 ? 3 : 5;
			const int STEPS = (SAMPLES + DIRECTIONS - 1) / DIRECTIONS;
			float ao = 0.0;
			for (int i = 0; i < DIRECTIONS; ++i) {
				
				float angle = float(i) / float(DIRECTIONS) * PI;
				vec4 sampleDir = vec4(cos(angle), sin(angle), 0., 0.5 + 0.5 * noiseTexel.w); 
				sampleDir.xyz = normalize(kernelMatrix * sampleDir.xyz);

				vec3 viewDir = normalize(-viewPos.xyz);
				vec3 sliceBitangent = normalize(cross(sampleDir.xyz, viewDir));
				vec3 sliceTangent = cross(sliceBitangent, viewDir);
				vec3 normalInSlice = normalize(viewNormal - sliceBitangent * dot(viewNormal, sliceBitangent));
				
				vec3 tangentToNormalInSlice = cross(normalInSlice, sliceBitangent);
				vec2 cosHorizons = vec2(dot(viewDir, tangentToNormalInSlice), dot(viewDir, -tangentToNormalInSlice));
				
				for (int j = 0; j < STEPS; ++j) {
					vec3 sampleViewOffset = sampleDir.xyz * radiusToUse * sampleDir.w * pow(float(j + 1) / float(STEPS), distanceExponent);	

					vec3 sampleSceneUvDepth = getSceneUvAndDepth(viewPos + sampleViewOffset);
					vec3 sampleSceneViewPos = getViewPosition(sampleSceneUvDepth.xy, sampleSceneUvDepth.z);
					vec3 viewDelta = sampleSceneViewPos - viewPos;
					if (abs(viewDelta.z) < thickness) {
						float sampleCosHorizon = dot(viewDir, normalize(viewDelta));
						cosHorizons.x += max(0., (sampleCosHorizon - cosHorizons.x) * mix(1., 2. / float(j + 2), distanceFallOff));
					}		

					sampleSceneUvDepth = getSceneUvAndDepth(viewPos - sampleViewOffset);
					sampleSceneViewPos = getViewPosition(sampleSceneUvDepth.xy, sampleSceneUvDepth.z);
					viewDelta = sampleSceneViewPos - viewPos;
					if (abs(viewDelta.z) < thickness) {
						float sampleCosHorizon = dot(viewDir, normalize(viewDelta));
						cosHorizons.y += max(0., (sampleCosHorizon - cosHorizons.y) * mix(1., 2. / float(j + 2), distanceFallOff));
					}
				}

				vec2 sinHorizons = sqrt(1. - cosHorizons * cosHorizons);
				float nx = dot(normalInSlice, sliceTangent);
				float ny = dot(normalInSlice, viewDir);
				float nxb = 1. / 2. * (acos(cosHorizons.y) - acos(cosHorizons.x) + sinHorizons.x * cosHorizons.x - sinHorizons.y * cosHorizons.y);
				float nyb = 1. / 2. * (2. - cosHorizons.x * cosHorizons.x - cosHorizons.y * cosHorizons.y);
				float occlusion = nx * nxb + ny * nyb;
				ao += occlusion;
			}

			ao = clamp(ao / float(DIRECTIONS), 0., 1.);		
		#if SCENE_CLIP_BOX == 1
			ao = mix(ao, 1., smoothstep(0., radiusToUse, boxDistance));
		#endif
			ao = pow(ao, scale);

			gl_FragColor = FRAGMENT_OUTPUT;
		}`},Va={defines:{PERSPECTIVE_CAMERA:1},uniforms:{tDepth:{value:null},cameraNear:{value:null},cameraFar:{value:null}},vertexShader:`
		varying vec2 vUv;

		void main() {
			vUv = uv;
			gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
		}`,fragmentShader:`
		uniform sampler2D tDepth;
		uniform float cameraNear;
		uniform float cameraFar;
		varying vec2 vUv;

		#include <packing>

		float getLinearDepth( const in vec2 screenPosition ) {
			#if PERSPECTIVE_CAMERA == 1
				float fragCoordZ = texture2D( tDepth, screenPosition ).x;
				float viewZ = perspectiveDepthToViewZ( fragCoordZ, cameraNear, cameraFar );
				return viewZToOrthographicDepth( viewZ, cameraNear, cameraFar );
			#else
				return texture2D( tDepth, screenPosition ).x;
			#endif
		}

		void main() {
			float depth = getLinearDepth( vUv );
			gl_FragColor = vec4( vec3( 1.0 - depth ), 1.0 );

		}`},Tl={uniforms:{tDiffuse:{value:null},intensity:{value:1}},vertexShader:`
		varying vec2 vUv;

		void main() {
			vUv = uv;
			gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
		}`,fragmentShader:`
		uniform float intensity;
		uniform sampler2D tDiffuse;
		varying vec2 vUv;

		void main() {
			vec4 texel = texture2D( tDiffuse, vUv );
			gl_FragColor = vec4(mix(vec3(1.), texel.rgb, intensity), texel.a);
		}`};function o2(i=5){const t=Math.floor(i)%2===0?Math.floor(i)+1:Math.floor(i),e=r2(t),n=e.length,s=new Uint8Array(n*4);for(let a=0;a<n;++a){const r=e[a],c=2*Math.PI*r/n,l=new D(Math.cos(c),Math.sin(c),0).normalize();s[a*4]=(l.x*.5+.5)*255,s[a*4+1]=(l.y*.5+.5)*255,s[a*4+2]=127,s[a*4+3]=255}const o=new _u(s,t,t);return o.wrapS=1e3,o.wrapT=1e3,o.needsUpdate=!0,o}function r2(i){const t=Math.floor(i)%2===0?Math.floor(i)+1:Math.floor(i),e=t*t,n=Array(e).fill(0);let s=Math.floor(t/2),o=t-1;for(let a=1;a<=e;){if(s===-1&&o===t?(o=t-2,s=0):(o===t&&(o=0),s<0&&(s=t-1)),n[s*t+o]!==0){o-=2,s++;continue}else n[s*t+o]=a++;o++,s--}return n}const Wa={defines:{SAMPLES:16,SAMPLE_VECTORS:yf(16,2,1),NORMAL_VECTOR_TYPE:1,DEPTH_VALUE_SOURCE:0},uniforms:{tDiffuse:{value:null},tNormal:{value:null},tDepth:{value:null},tNoise:{value:null},resolution:{value:new bt},cameraProjectionMatrixInverse:{value:new Nt},lumaPhi:{value:5},depthPhi:{value:5},normalPhi:{value:5},radius:{value:4},index:{value:0}},vertexShader:`

		varying vec2 vUv;

		void main() {
			vUv = uv;
			gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
		}`,fragmentShader:`

		varying vec2 vUv;

		uniform sampler2D tDiffuse;
		uniform sampler2D tNormal;
		uniform sampler2D tDepth;
		uniform sampler2D tNoise;
		uniform vec2 resolution;
		uniform mat4 cameraProjectionMatrixInverse;
		uniform float lumaPhi;
		uniform float depthPhi;
		uniform float normalPhi;
		uniform float radius;
		uniform int index;
		
		#include <common>
		#include <packing>

		#ifndef SAMPLE_LUMINANCE
		#define SAMPLE_LUMINANCE dot(vec3(0.2125, 0.7154, 0.0721), a)
		#endif

		#ifndef FRAGMENT_OUTPUT
		#define FRAGMENT_OUTPUT vec4(denoised, 1.)
		#endif

		float getLuminance(const in vec3 a) {
			return SAMPLE_LUMINANCE;
		}

		const vec3 poissonDisk[SAMPLES] = SAMPLE_VECTORS;

		vec3 getViewPosition(const in vec2 screenPosition, const in float depth) {
			vec4 clipSpacePosition = vec4(vec3(screenPosition, depth) * 2.0 - 1.0, 1.0);
			vec4 viewSpacePosition = cameraProjectionMatrixInverse * clipSpacePosition;
			return viewSpacePosition.xyz / viewSpacePosition.w;
		}
		
		float getDepth(const vec2 uv) {
		#if DEPTH_VALUE_SOURCE == 1    
			return textureLod(tDepth, uv.xy, 0.0).a;
		#else
			return textureLod(tDepth, uv.xy, 0.0).r;
		#endif
		}

		float fetchDepth(const ivec2 uv) {
			#if DEPTH_VALUE_SOURCE == 1    
				return texelFetch(tDepth, uv.xy, 0).a;
			#else
				return texelFetch(tDepth, uv.xy, 0).r;
			#endif
		}

		vec3 computeNormalFromDepth(const vec2 uv) {
			vec2 size = vec2(textureSize(tDepth, 0));
			ivec2 p = ivec2(uv * size);
			float c0 = fetchDepth(p);
			float l2 = fetchDepth(p - ivec2(2, 0));
			float l1 = fetchDepth(p - ivec2(1, 0));
			float r1 = fetchDepth(p + ivec2(1, 0));
			float r2 = fetchDepth(p + ivec2(2, 0));
			float b2 = fetchDepth(p - ivec2(0, 2));
			float b1 = fetchDepth(p - ivec2(0, 1));
			float t1 = fetchDepth(p + ivec2(0, 1));
			float t2 = fetchDepth(p + ivec2(0, 2));
			float dl = abs((2.0 * l1 - l2) - c0);
			float dr = abs((2.0 * r1 - r2) - c0);
			float db = abs((2.0 * b1 - b2) - c0);
			float dt = abs((2.0 * t1 - t2) - c0);
			vec3 ce = getViewPosition(uv, c0).xyz;
			vec3 dpdx = (dl < dr) ?  ce - getViewPosition((uv - vec2(1.0 / size.x, 0.0)), l1).xyz
									: -ce + getViewPosition((uv + vec2(1.0 / size.x, 0.0)), r1).xyz;
			vec3 dpdy = (db < dt) ?  ce - getViewPosition((uv - vec2(0.0, 1.0 / size.y)), b1).xyz
									: -ce + getViewPosition((uv + vec2(0.0, 1.0 / size.y)), t1).xyz;
			return normalize(cross(dpdx, dpdy));
		}

		vec3 getViewNormal(const vec2 uv) {
		#if NORMAL_VECTOR_TYPE == 2
			return normalize(textureLod(tNormal, uv, 0.).rgb);
		#elif NORMAL_VECTOR_TYPE == 1
			return unpackRGBToNormal(textureLod(tNormal, uv, 0.).rgb);
		#else
			return computeNormalFromDepth(uv);
		#endif
		}

		void denoiseSample(in vec3 center, in vec3 viewNormal, in vec3 viewPos, in vec2 sampleUv, inout vec3 denoised, inout float totalWeight) {
			vec4 sampleTexel = textureLod(tDiffuse, sampleUv, 0.0);
			float sampleDepth = getDepth(sampleUv);
			vec3 sampleNormal = getViewNormal(sampleUv);
			vec3 neighborColor = sampleTexel.rgb;
			vec3 viewPosSample = getViewPosition(sampleUv, sampleDepth);
			
			float normalDiff = dot(viewNormal, sampleNormal);
			float normalSimilarity = pow(max(normalDiff, 0.), normalPhi);
			float lumaDiff = abs(getLuminance(neighborColor) - getLuminance(center));
			float lumaSimilarity = max(1.0 - lumaDiff / lumaPhi, 0.0);
			float depthDiff = abs(dot(viewPos - viewPosSample, viewNormal));
			float depthSimilarity = max(1. - depthDiff / depthPhi, 0.);
			float w = lumaSimilarity * depthSimilarity * normalSimilarity;
		
			denoised += w * neighborColor;
			totalWeight += w;
		}
		
		void main() {
			float depth = getDepth(vUv.xy);	
			vec3 viewNormal = getViewNormal(vUv);	
			if (depth == 1. || dot(viewNormal, viewNormal) == 0.) {
				discard;
				return;
			}
			vec4 texel = textureLod(tDiffuse, vUv, 0.0);
			vec3 center = texel.rgb;
			vec3 viewPos = getViewPosition(vUv, depth);

			vec2 noiseResolution = vec2(textureSize(tNoise, 0));
			vec2 noiseUv = vUv * resolution / noiseResolution;
			vec4 noiseTexel = textureLod(tNoise, noiseUv, 0.0);
      		vec2 noiseVec = vec2(sin(noiseTexel[index % 4] * 2. * PI), cos(noiseTexel[index % 4] * 2. * PI));
    		mat2 rotationMatrix = mat2(noiseVec.x, -noiseVec.y, noiseVec.x, noiseVec.y);
		
			float totalWeight = 1.0;
			vec3 denoised = texel.rgb;
			for (int i = 0; i < SAMPLES; i++) {
				vec3 sampleDir = poissonDisk[i];
				vec2 offset = rotationMatrix * (sampleDir.xy * (1. + sampleDir.z * (radius - 1.)) / resolution);
				vec2 sampleUv = vUv + offset;
				denoiseSample(center, viewNormal, viewPos, sampleUv, denoised, totalWeight);
			}
		
			if (totalWeight > 0.) { 
				denoised /= totalWeight;
			}
			gl_FragColor = FRAGMENT_OUTPUT;
		}`};function yf(i,t,e){const n=a2(i,t,e);let s="vec3[SAMPLES](";for(let o=0;o<i;o++){const a=n[o];s+=`vec3(${a.x}, ${a.y}, ${a.z})${o<i-1?",":")"}`}return s}function a2(i,t,e){const n=[];for(let s=0;s<i;s++){const o=2*Math.PI*t*s/i,a=Math.pow(s/(i-1),e);n.push(new D(Math.cos(o),Math.sin(o),a))}return n}class c2{constructor(t=Math){this.grad3=[[1,1,0],[-1,1,0],[1,-1,0],[-1,-1,0],[1,0,1],[-1,0,1],[1,0,-1],[-1,0,-1],[0,1,1],[0,-1,1],[0,1,-1],[0,-1,-1]],this.grad4=[[0,1,1,1],[0,1,1,-1],[0,1,-1,1],[0,1,-1,-1],[0,-1,1,1],[0,-1,1,-1],[0,-1,-1,1],[0,-1,-1,-1],[1,0,1,1],[1,0,1,-1],[1,0,-1,1],[1,0,-1,-1],[-1,0,1,1],[-1,0,1,-1],[-1,0,-1,1],[-1,0,-1,-1],[1,1,0,1],[1,1,0,-1],[1,-1,0,1],[1,-1,0,-1],[-1,1,0,1],[-1,1,0,-1],[-1,-1,0,1],[-1,-1,0,-1],[1,1,1,0],[1,1,-1,0],[1,-1,1,0],[1,-1,-1,0],[-1,1,1,0],[-1,1,-1,0],[-1,-1,1,0],[-1,-1,-1,0]],this.p=[];for(let e=0;e<256;e++)this.p[e]=Math.floor(t.random()*256);this.perm=[];for(let e=0;e<512;e++)this.perm[e]=this.p[e&255];this.simplex=[[0,1,2,3],[0,1,3,2],[0,0,0,0],[0,2,3,1],[0,0,0,0],[0,0,0,0],[0,0,0,0],[1,2,3,0],[0,2,1,3],[0,0,0,0],[0,3,1,2],[0,3,2,1],[0,0,0,0],[0,0,0,0],[0,0,0,0],[1,3,2,0],[0,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0],[1,2,0,3],[0,0,0,0],[1,3,0,2],[0,0,0,0],[0,0,0,0],[0,0,0,0],[2,3,0,1],[2,3,1,0],[1,0,2,3],[1,0,3,2],[0,0,0,0],[0,0,0,0],[0,0,0,0],[2,0,3,1],[0,0,0,0],[2,1,3,0],[0,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0],[2,0,1,3],[0,0,0,0],[0,0,0,0],[0,0,0,0],[3,0,1,2],[3,0,2,1],[0,0,0,0],[3,1,2,0],[2,1,0,3],[0,0,0,0],[0,0,0,0],[0,0,0,0],[3,1,0,2],[0,0,0,0],[3,2,0,1],[3,2,1,0]]}dot(t,e,n){return t[0]*e+t[1]*n}dot3(t,e,n,s){return t[0]*e+t[1]*n+t[2]*s}dot4(t,e,n,s,o){return t[0]*e+t[1]*n+t[2]*s+t[3]*o}noise(t,e){let n,s,o;const a=.5*(Math.sqrt(3)-1),r=(t+e)*a,c=Math.floor(t+r),l=Math.floor(e+r),u=(3-Math.sqrt(3))/6,d=(c+l)*u,f=c-d,h=l-d,p=t-f,_=e-h;let m,g;p>_?(m=1,g=0):(m=0,g=1);const S=p-m+u,x=_-g+u,M=p-1+2*u,I=_-1+2*u,P=c&255,U=l&255,w=this.perm[P+this.perm[U]]%12,T=this.perm[P+m+this.perm[U+g]]%12,A=this.perm[P+1+this.perm[U+1]]%12;let b=.5-p*p-_*_;b<0?n=0:(b*=b,n=b*b*this.dot(this.grad3[w],p,_));let E=.5-S*S-x*x;E<0?s=0:(E*=E,s=E*E*this.dot(this.grad3[T],S,x));let y=.5-M*M-I*I;return y<0?o=0:(y*=y,o=y*y*this.dot(this.grad3[A],M,I)),70*(n+s+o)}noise3d(t,e,n){let s,o,a,r;const l=(t+e+n)*.3333333333333333,u=Math.floor(t+l),d=Math.floor(e+l),f=Math.floor(n+l),h=1/6,p=(u+d+f)*h,_=u-p,m=d-p,g=f-p,S=t-_,x=e-m,M=n-g;let I,P,U,w,T,A;S>=x?x>=M?(I=1,P=0,U=0,w=1,T=1,A=0):S>=M?(I=1,P=0,U=0,w=1,T=0,A=1):(I=0,P=0,U=1,w=1,T=0,A=1):x<M?(I=0,P=0,U=1,w=0,T=1,A=1):S<M?(I=0,P=1,U=0,w=0,T=1,A=1):(I=0,P=1,U=0,w=1,T=1,A=0);const b=S-I+h,E=x-P+h,y=M-U+h,v=S-w+2*h,C=x-T+2*h,G=M-A+2*h,N=S-1+3*h,R=x-1+3*h,L=M-1+3*h,F=u&255,Y=d&255,H=f&255,k=this.perm[F+this.perm[Y+this.perm[H]]]%12,z=this.perm[F+I+this.perm[Y+P+this.perm[H+U]]]%12,q=this.perm[F+w+this.perm[Y+T+this.perm[H+A]]]%12,J=this.perm[F+1+this.perm[Y+1+this.perm[H+1]]]%12;let j=.6-S*S-x*x-M*M;j<0?s=0:(j*=j,s=j*j*this.dot3(this.grad3[k],S,x,M));let rt=.6-b*b-E*E-y*y;rt<0?o=0:(rt*=rt,o=rt*rt*this.dot3(this.grad3[z],b,E,y));let ft=.6-v*v-C*C-G*G;ft<0?a=0:(ft*=ft,a=ft*ft*this.dot3(this.grad3[q],v,C,G));let vt=.6-N*N-R*R-L*L;return vt<0?r=0:(vt*=vt,r=vt*vt*this.dot3(this.grad3[J],N,R,L)),32*(s+o+a+r)}noise4d(t,e,n,s){const o=this.grad4,a=this.simplex,r=this.perm,c=(Math.sqrt(5)-1)/4,l=(5-Math.sqrt(5))/20;let u,d,f,h,p;const _=(t+e+n+s)*c,m=Math.floor(t+_),g=Math.floor(e+_),S=Math.floor(n+_),x=Math.floor(s+_),M=(m+g+S+x)*l,I=m-M,P=g-M,U=S-M,w=x-M,T=t-I,A=e-P,b=n-U,E=s-w,y=T>A?32:0,v=T>b?16:0,C=A>b?8:0,G=T>E?4:0,N=A>E?2:0,R=b>E?1:0,L=y+v+C+G+N+R,F=a[L][0]>=3?1:0,Y=a[L][1]>=3?1:0,H=a[L][2]>=3?1:0,k=a[L][3]>=3?1:0,z=a[L][0]>=2?1:0,q=a[L][1]>=2?1:0,J=a[L][2]>=2?1:0,j=a[L][3]>=2?1:0,rt=a[L][0]>=1?1:0,ft=a[L][1]>=1?1:0,vt=a[L][2]>=1?1:0,dt=a[L][3]>=1?1:0,lt=T-F+l,gt=A-Y+l,V=b-H+l,Ct=E-k+l,_t=T-z+2*l,Mt=A-q+2*l,xt=b-J+2*l,Gt=E-j+2*l,Rt=T-rt+3*l,W=A-ft+3*l,B=b-vt+3*l,nt=E-dt+3*l,Q=T-1+4*l,tt=A-1+4*l,$=b-1+4*l,pt=E-1+4*l,ut=m&255,ht=g&255,Tt=S&255,K=x&255,st=r[ut+r[ht+r[Tt+r[K]]]]%32,St=r[ut+F+r[ht+Y+r[Tt+H+r[K+k]]]]%32,Ot=r[ut+z+r[ht+q+r[Tt+J+r[K+j]]]]%32,yt=r[ut+rt+r[ht+ft+r[Tt+vt+r[K+dt]]]]%32,Zt=r[ut+1+r[ht+1+r[Tt+1+r[K+1]]]]%32;let Lt=.6-T*T-A*A-b*b-E*E;Lt<0?u=0:(Lt*=Lt,u=Lt*Lt*this.dot4(o[st],T,A,b,E));let jt=.6-lt*lt-gt*gt-V*V-Ct*Ct;jt<0?d=0:(jt*=jt,d=jt*jt*this.dot4(o[St],lt,gt,V,Ct));let Z=.6-_t*_t-Mt*Mt-xt*xt-Gt*Gt;Z<0?f=0:(Z*=Z,f=Z*Z*this.dot4(o[Ot],_t,Mt,xt,Gt));let At=.6-Rt*Rt-W*W-B*B-nt*nt;At<0?h=0:(At*=At,h=At*At*this.dot4(o[yt],Rt,W,B,nt));let ot=.6-Q*Q-tt*tt-$*$-pt*pt;return ot<0?p=0:(ot*=ot,p=ot*ot*this.dot4(o[Zt],Q,tt,$,pt)),27*(u+d+f+h+p)}}class _s extends mo{constructor(t,e,n,s,o,a,r){super(),this.width=n!==void 0?n:512,this.height=s!==void 0?s:512,this.clear=!0,this.camera=e,this.scene=t,this.output=0,this._renderGBuffer=!0,this._visibilityCache=new Map,this.blendIntensity=1,this.pdRings=2,this.pdRadiusExponent=2,this.pdSamples=16,this.gtaoNoiseTexture=o2(),this.pdNoiseTexture=this.generateNoise(),this.gtaoRenderTarget=new li(this.width,this.height,{type:1016}),this.pdRenderTarget=this.gtaoRenderTarget.clone(),this.gtaoMaterial=new Fe({defines:Object.assign({},ka.defines),uniforms:ns.clone(ka.uniforms),vertexShader:ka.vertexShader,fragmentShader:ka.fragmentShader,blending:0,depthTest:!1,depthWrite:!1}),this.gtaoMaterial.defines.PERSPECTIVE_CAMERA=this.camera.isPerspectiveCamera?1:0,this.gtaoMaterial.uniforms.tNoise.value=this.gtaoNoiseTexture,this.gtaoMaterial.uniforms.resolution.value.set(this.width,this.height),this.gtaoMaterial.uniforms.cameraNear.value=this.camera.near,this.gtaoMaterial.uniforms.cameraFar.value=this.camera.far,this.normalMaterial=new j0,this.normalMaterial.blending=0,this.pdMaterial=new Fe({defines:Object.assign({},Wa.defines),uniforms:ns.clone(Wa.uniforms),vertexShader:Wa.vertexShader,fragmentShader:Wa.fragmentShader,depthTest:!1,depthWrite:!1}),this.pdMaterial.uniforms.tDiffuse.value=this.gtaoRenderTarget.texture,this.pdMaterial.uniforms.tNoise.value=this.pdNoiseTexture,this.pdMaterial.uniforms.resolution.value.set(this.width,this.height),this.pdMaterial.uniforms.lumaPhi.value=10,this.pdMaterial.uniforms.depthPhi.value=2,this.pdMaterial.uniforms.normalPhi.value=3,this.pdMaterial.uniforms.radius.value=8,this.depthRenderMaterial=new Fe({defines:Object.assign({},Va.defines),uniforms:ns.clone(Va.uniforms),vertexShader:Va.vertexShader,fragmentShader:Va.fragmentShader,blending:0}),this.depthRenderMaterial.uniforms.cameraNear.value=this.camera.near,this.depthRenderMaterial.uniforms.cameraFar.value=this.camera.far,this.copyMaterial=new Fe({uniforms:ns.clone(ta.uniforms),vertexShader:ta.vertexShader,fragmentShader:ta.fragmentShader,transparent:!0,depthTest:!1,depthWrite:!1,blendSrc:208,blendDst:200,blendEquation:100,blendSrcAlpha:206,blendDstAlpha:200,blendEquationAlpha:100}),this.blendMaterial=new Fe({uniforms:ns.clone(Tl.uniforms),vertexShader:Tl.vertexShader,fragmentShader:Tl.fragmentShader,transparent:!0,depthTest:!1,depthWrite:!1,blending:5,blendSrc:208,blendDst:200,blendEquation:100,blendSrcAlpha:206,blendDstAlpha:200,blendEquationAlpha:100}),this.fsQuad=new Fc(null),this.originalClearColor=new zt,this.setGBuffer(o?o.depthTexture:void 0,o?o.normalTexture:void 0),a!==void 0&&this.updateGtaoMaterial(a),r!==void 0&&this.updatePdMaterial(r)}dispose(){this.gtaoNoiseTexture.dispose(),this.pdNoiseTexture.dispose(),this.normalRenderTarget.dispose(),this.gtaoRenderTarget.dispose(),this.pdRenderTarget.dispose(),this.normalMaterial.dispose(),this.pdMaterial.dispose(),this.copyMaterial.dispose(),this.depthRenderMaterial.dispose(),this.fsQuad.dispose()}get gtaoMap(){return this.pdRenderTarget.texture}setGBuffer(t,e){t!==void 0?(this.depthTexture=t,this.normalTexture=e,this._renderGBuffer=!1):(this.depthTexture=new xu,this.depthTexture.format=1027,this.depthTexture.type=1020,this.normalRenderTarget=new li(this.width,this.height,{minFilter:1003,magFilter:1003,type:1016,depthTexture:this.depthTexture}),this.normalTexture=this.normalRenderTarget.texture,this._renderGBuffer=!0);const n=this.normalTexture?1:0,s=this.depthTexture===this.normalTexture?"w":"x";this.gtaoMaterial.defines.NORMAL_VECTOR_TYPE=n,this.gtaoMaterial.defines.DEPTH_SWIZZLING=s,this.gtaoMaterial.uniforms.tNormal.value=this.normalTexture,this.gtaoMaterial.uniforms.tDepth.value=this.depthTexture,this.pdMaterial.defines.NORMAL_VECTOR_TYPE=n,this.pdMaterial.defines.DEPTH_SWIZZLING=s,this.pdMaterial.uniforms.tNormal.value=this.normalTexture,this.pdMaterial.uniforms.tDepth.value=this.depthTexture,this.depthRenderMaterial.uniforms.tDepth.value=this.normalRenderTarget.depthTexture}setSceneClipBox(t){t?(this.gtaoMaterial.needsUpdate=this.gtaoMaterial.defines.SCENE_CLIP_BOX!==1,this.gtaoMaterial.defines.SCENE_CLIP_BOX=1,this.gtaoMaterial.uniforms.sceneBoxMin.value.copy(t.min),this.gtaoMaterial.uniforms.sceneBoxMax.value.copy(t.max)):(this.gtaoMaterial.needsUpdate=this.gtaoMaterial.defines.SCENE_CLIP_BOX===0,this.gtaoMaterial.defines.SCENE_CLIP_BOX=0)}updateGtaoMaterial(t){t.radius!==void 0&&(this.gtaoMaterial.uniforms.radius.value=t.radius),t.distanceExponent!==void 0&&(this.gtaoMaterial.uniforms.distanceExponent.value=t.distanceExponent),t.thickness!==void 0&&(this.gtaoMaterial.uniforms.thickness.value=t.thickness),t.distanceFallOff!==void 0&&(this.gtaoMaterial.uniforms.distanceFallOff.value=t.distanceFallOff,this.gtaoMaterial.needsUpdate=!0),t.scale!==void 0&&(this.gtaoMaterial.uniforms.scale.value=t.scale),t.samples!==void 0&&t.samples!==this.gtaoMaterial.defines.SAMPLES&&(this.gtaoMaterial.defines.SAMPLES=t.samples,this.gtaoMaterial.needsUpdate=!0),t.screenSpaceRadius!==void 0&&(t.screenSpaceRadius?1:0)!==this.gtaoMaterial.defines.SCREEN_SPACE_RADIUS&&(this.gtaoMaterial.defines.SCREEN_SPACE_RADIUS=t.screenSpaceRadius?1:0,this.gtaoMaterial.needsUpdate=!0)}updatePdMaterial(t){let e=!1;t.lumaPhi!==void 0&&(this.pdMaterial.uniforms.lumaPhi.value=t.lumaPhi),t.depthPhi!==void 0&&(this.pdMaterial.uniforms.depthPhi.value=t.depthPhi),t.normalPhi!==void 0&&(this.pdMaterial.uniforms.normalPhi.value=t.normalPhi),t.radius!==void 0&&t.radius!==this.radius&&(this.pdMaterial.uniforms.radius.value=t.radius),t.radiusExponent!==void 0&&t.radiusExponent!==this.pdRadiusExponent&&(this.pdRadiusExponent=t.radiusExponent,e=!0),t.rings!==void 0&&t.rings!==this.pdRings&&(this.pdRings=t.rings,e=!0),t.samples!==void 0&&t.samples!==this.pdSamples&&(this.pdSamples=t.samples,e=!0),e&&(this.pdMaterial.defines.SAMPLES=this.pdSamples,this.pdMaterial.defines.SAMPLE_VECTORS=yf(this.pdSamples,this.pdRings,this.pdRadiusExponent),this.pdMaterial.needsUpdate=!0)}render(t,e,n){switch(this._renderGBuffer&&(this.overrideVisibility(),this.renderOverride(t,this.normalMaterial,this.normalRenderTarget,7829503,1),this.restoreVisibility()),this.gtaoMaterial.uniforms.cameraNear.value=this.camera.near,this.gtaoMaterial.uniforms.cameraFar.value=this.camera.far,this.gtaoMaterial.uniforms.cameraProjectionMatrix.value.copy(this.camera.projectionMatrix),this.gtaoMaterial.uniforms.cameraProjectionMatrixInverse.value.copy(this.camera.projectionMatrixInverse),this.gtaoMaterial.uniforms.cameraWorldMatrix.value.copy(this.camera.matrixWorld),this.renderPass(t,this.gtaoMaterial,this.gtaoRenderTarget,16777215,1),this.pdMaterial.uniforms.cameraProjectionMatrixInverse.value.copy(this.camera.projectionMatrixInverse),this.renderPass(t,this.pdMaterial,this.pdRenderTarget,16777215,1),this.output){case _s.OUTPUT.Off:break;case _s.OUTPUT.Diffuse:this.copyMaterial.uniforms.tDiffuse.value=n.texture,this.copyMaterial.blending=0,this.renderPass(t,this.copyMaterial,this.renderToScreen?null:e);break;case _s.OUTPUT.AO:this.copyMaterial.uniforms.tDiffuse.value=this.gtaoRenderTarget.texture,this.copyMaterial.blending=0,this.renderPass(t,this.copyMaterial,this.renderToScreen?null:e);break;case _s.OUTPUT.Denoise:this.copyMaterial.uniforms.tDiffuse.value=this.pdRenderTarget.texture,this.copyMaterial.blending=0,this.renderPass(t,this.copyMaterial,this.renderToScreen?null:e);break;case _s.OUTPUT.Depth:this.depthRenderMaterial.uniforms.cameraNear.value=this.camera.near,this.depthRenderMaterial.uniforms.cameraFar.value=this.camera.far,this.renderPass(t,this.depthRenderMaterial,this.renderToScreen?null:e);break;case _s.OUTPUT.Normal:this.copyMaterial.uniforms.tDiffuse.value=this.normalRenderTarget.texture,this.copyMaterial.blending=0,this.renderPass(t,this.copyMaterial,this.renderToScreen?null:e);break;case _s.OUTPUT.Default:this.copyMaterial.uniforms.tDiffuse.value=n.texture,this.copyMaterial.blending=0,this.renderPass(t,this.copyMaterial,this.renderToScreen?null:e),this.blendMaterial.uniforms.intensity.value=this.blendIntensity,this.blendMaterial.uniforms.tDiffuse.value=this.pdRenderTarget.texture,this.renderPass(t,this.blendMaterial,this.renderToScreen?null:e);break;default:console.warn("THREE.GTAOPass: Unknown output type.")}}renderPass(t,e,n,s,o){t.getClearColor(this.originalClearColor);const a=t.getClearAlpha(),r=t.autoClear;t.setRenderTarget(n),t.autoClear=!1,s!=null&&(t.setClearColor(s),t.setClearAlpha(o||0),t.clear()),this.fsQuad.material=e,this.fsQuad.render(t),t.autoClear=r,t.setClearColor(this.originalClearColor),t.setClearAlpha(a)}renderOverride(t,e,n,s,o){t.getClearColor(this.originalClearColor);const a=t.getClearAlpha(),r=t.autoClear;t.setRenderTarget(n),t.autoClear=!1,s=e.clearColor||s,o=e.clearAlpha||o,s!=null&&(t.setClearColor(s),t.setClearAlpha(o||0),t.clear()),this.scene.overrideMaterial=e,t.render(this.scene,this.camera),this.scene.overrideMaterial=null,t.autoClear=r,t.setClearColor(this.originalClearColor),t.setClearAlpha(a)}setSize(t,e){this.width=t,this.height=e,this.gtaoRenderTarget.setSize(t,e),this.normalRenderTarget.setSize(t,e),this.pdRenderTarget.setSize(t,e),this.gtaoMaterial.uniforms.resolution.value.set(t,e),this.gtaoMaterial.uniforms.cameraProjectionMatrix.value.copy(this.camera.projectionMatrix),this.gtaoMaterial.uniforms.cameraProjectionMatrixInverse.value.copy(this.camera.projectionMatrixInverse),this.pdMaterial.uniforms.resolution.value.set(t,e),this.pdMaterial.uniforms.cameraProjectionMatrixInverse.value.copy(this.camera.projectionMatrixInverse)}overrideVisibility(){const t=this.scene,e=this._visibilityCache;t.traverse(function(n){e.set(n,n.visible),(n.isPoints||n.isLine)&&(n.visible=!1)})}restoreVisibility(){const t=this.scene,e=this._visibilityCache;t.traverse(function(n){const s=e.get(n);n.visible=s}),e.clear()}generateNoise(t=64){const e=new c2,n=t*t*4,s=new Uint8Array(n);for(let a=0;a<t;a++)for(let r=0;r<t;r++){const c=a,l=r;s[(a*t+r)*4]=(e.noise(c,l)*.5+.5)*255,s[(a*t+r)*4+1]=(e.noise(c+t,l)*.5+.5)*255,s[(a*t+r)*4+2]=(e.noise(c,l+t)*.5+.5)*255,s[(a*t+r)*4+3]=(e.noise(c+t,l+t)*.5+.5)*255}const o=new _u(s,t,t,1023,1009);return o.wrapS=1e3,o.wrapT=1e3,o.needsUpdate=!0,o}}_s.OUTPUT={Off:-1,Default:0,Diffuse:1,Depth:2,Normal:3,AO:4,Denoise:5};const l2={uniforms:{tDiffuse:{value:null},luminosityThreshold:{value:1},smoothWidth:{value:1},defaultColor:{value:new zt(0)},defaultOpacity:{value:0}},vertexShader:`

		varying vec2 vUv;

		void main() {

			vUv = uv;

			gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );

		}`,fragmentShader:`

		uniform sampler2D tDiffuse;
		uniform vec3 defaultColor;
		uniform float defaultOpacity;
		uniform float luminosityThreshold;
		uniform float smoothWidth;

		varying vec2 vUv;

		void main() {

			vec4 texel = texture2D( tDiffuse, vUv );

			float v = luminance( texel.xyz );

			vec4 outputColor = vec4( defaultColor.rgb, defaultOpacity );

			float alpha = smoothstep( luminosityThreshold, luminosityThreshold + smoothWidth, v );

			gl_FragColor = mix( outputColor, texel, alpha );

		}`};class sa extends mo{constructor(t,e,n,s){super(),this.strength=e!==void 0?e:1,this.radius=n,this.threshold=s,this.resolution=t!==void 0?new bt(t.x,t.y):new bt(256,256),this.clearColor=new zt(0,0,0),this.renderTargetsHorizontal=[],this.renderTargetsVertical=[],this.nMips=5;let o=Math.round(this.resolution.x/2),a=Math.round(this.resolution.y/2);this.renderTargetBright=new li(o,a,{type:1016}),this.renderTargetBright.texture.name="UnrealBloomPass.bright",this.renderTargetBright.texture.generateMipmaps=!1;for(let d=0;d<this.nMips;d++){const f=new li(o,a,{type:1016});f.texture.name="UnrealBloomPass.h"+d,f.texture.generateMipmaps=!1,this.renderTargetsHorizontal.push(f);const h=new li(o,a,{type:1016});h.texture.name="UnrealBloomPass.v"+d,h.texture.generateMipmaps=!1,this.renderTargetsVertical.push(h),o=Math.round(o/2),a=Math.round(a/2)}const r=l2;this.highPassUniforms=ns.clone(r.uniforms),this.highPassUniforms.luminosityThreshold.value=s,this.highPassUniforms.smoothWidth.value=.01,this.materialHighPassFilter=new Fe({uniforms:this.highPassUniforms,vertexShader:r.vertexShader,fragmentShader:r.fragmentShader}),this.separableBlurMaterials=[];const c=[3,5,7,9,11];o=Math.round(this.resolution.x/2),a=Math.round(this.resolution.y/2);for(let d=0;d<this.nMips;d++)this.separableBlurMaterials.push(this.getSeparableBlurMaterial(c[d])),this.separableBlurMaterials[d].uniforms.invSize.value=new bt(1/o,1/a),o=Math.round(o/2),a=Math.round(a/2);this.compositeMaterial=this.getCompositeMaterial(this.nMips),this.compositeMaterial.uniforms.blurTexture1.value=this.renderTargetsVertical[0].texture,this.compositeMaterial.uniforms.blurTexture2.value=this.renderTargetsVertical[1].texture,this.compositeMaterial.uniforms.blurTexture3.value=this.renderTargetsVertical[2].texture,this.compositeMaterial.uniforms.blurTexture4.value=this.renderTargetsVertical[3].texture,this.compositeMaterial.uniforms.blurTexture5.value=this.renderTargetsVertical[4].texture,this.compositeMaterial.uniforms.bloomStrength.value=e,this.compositeMaterial.uniforms.bloomRadius.value=.1;const l=[1,.8,.6,.4,.2];this.compositeMaterial.uniforms.bloomFactors.value=l,this.bloomTintColors=[new D(1,1,1),new D(1,1,1),new D(1,1,1),new D(1,1,1),new D(1,1,1)],this.compositeMaterial.uniforms.bloomTintColors.value=this.bloomTintColors;const u=ta;this.copyUniforms=ns.clone(u.uniforms),this.blendMaterial=new Fe({uniforms:this.copyUniforms,vertexShader:u.vertexShader,fragmentShader:u.fragmentShader,blending:2,depthTest:!1,depthWrite:!1,transparent:!0}),this.enabled=!0,this.needsSwap=!1,this._oldClearColor=new zt,this.oldClearAlpha=1,this.basic=new gu,this.fsQuad=new Fc(null)}dispose(){for(let t=0;t<this.renderTargetsHorizontal.length;t++)this.renderTargetsHorizontal[t].dispose();for(let t=0;t<this.renderTargetsVertical.length;t++)this.renderTargetsVertical[t].dispose();this.renderTargetBright.dispose();for(let t=0;t<this.separableBlurMaterials.length;t++)this.separableBlurMaterials[t].dispose();this.compositeMaterial.dispose(),this.blendMaterial.dispose(),this.basic.dispose(),this.fsQuad.dispose()}setSize(t,e){let n=Math.round(t/2),s=Math.round(e/2);this.renderTargetBright.setSize(n,s);for(let o=0;o<this.nMips;o++)this.renderTargetsHorizontal[o].setSize(n,s),this.renderTargetsVertical[o].setSize(n,s),this.separableBlurMaterials[o].uniforms.invSize.value=new bt(1/n,1/s),n=Math.round(n/2),s=Math.round(s/2)}render(t,e,n,s,o){t.getClearColor(this._oldClearColor),this.oldClearAlpha=t.getClearAlpha();const a=t.autoClear;t.autoClear=!1,t.setClearColor(this.clearColor,0),o&&t.state.buffers.stencil.setTest(!1),this.renderToScreen&&(this.fsQuad.material=this.basic,this.basic.map=n.texture,t.setRenderTarget(null),t.clear(),this.fsQuad.render(t)),this.highPassUniforms.tDiffuse.value=n.texture,this.highPassUniforms.luminosityThreshold.value=this.threshold,this.fsQuad.material=this.materialHighPassFilter,t.setRenderTarget(this.renderTargetBright),t.clear(),this.fsQuad.render(t);let r=this.renderTargetBright;for(let c=0;c<this.nMips;c++)this.fsQuad.material=this.separableBlurMaterials[c],this.separableBlurMaterials[c].uniforms.colorTexture.value=r.texture,this.separableBlurMaterials[c].uniforms.direction.value=sa.BlurDirectionX,t.setRenderTarget(this.renderTargetsHorizontal[c]),t.clear(),this.fsQuad.render(t),this.separableBlurMaterials[c].uniforms.colorTexture.value=this.renderTargetsHorizontal[c].texture,this.separableBlurMaterials[c].uniforms.direction.value=sa.BlurDirectionY,t.setRenderTarget(this.renderTargetsVertical[c]),t.clear(),this.fsQuad.render(t),r=this.renderTargetsVertical[c];this.fsQuad.material=this.compositeMaterial,this.compositeMaterial.uniforms.bloomStrength.value=this.strength,this.compositeMaterial.uniforms.bloomRadius.value=this.radius,this.compositeMaterial.uniforms.bloomTintColors.value=this.bloomTintColors,t.setRenderTarget(this.renderTargetsHorizontal[0]),t.clear(),this.fsQuad.render(t),this.fsQuad.material=this.blendMaterial,this.copyUniforms.tDiffuse.value=this.renderTargetsHorizontal[0].texture,o&&t.state.buffers.stencil.setTest(!0),this.renderToScreen?(t.setRenderTarget(null),this.fsQuad.render(t)):(t.setRenderTarget(n),this.fsQuad.render(t)),t.setClearColor(this._oldClearColor,this.oldClearAlpha),t.autoClear=a}getSeparableBlurMaterial(t){const e=[];for(let n=0;n<t;n++)e.push(.39894*Math.exp(-.5*n*n/(t*t))/t);return new Fe({defines:{KERNEL_RADIUS:t},uniforms:{colorTexture:{value:null},invSize:{value:new bt(.5,.5)},direction:{value:new bt(.5,.5)},gaussianCoefficients:{value:e}},vertexShader:`varying vec2 vUv;
				void main() {
					vUv = uv;
					gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
				}`,fragmentShader:`#include <common>
				varying vec2 vUv;
				uniform sampler2D colorTexture;
				uniform vec2 invSize;
				uniform vec2 direction;
				uniform float gaussianCoefficients[KERNEL_RADIUS];

				void main() {
					float weightSum = gaussianCoefficients[0];
					vec3 diffuseSum = texture2D( colorTexture, vUv ).rgb * weightSum;
					for( int i = 1; i < KERNEL_RADIUS; i ++ ) {
						float x = float(i);
						float w = gaussianCoefficients[i];
						vec2 uvOffset = direction * invSize * x;
						vec3 sample1 = texture2D( colorTexture, vUv + uvOffset ).rgb;
						vec3 sample2 = texture2D( colorTexture, vUv - uvOffset ).rgb;
						diffuseSum += (sample1 + sample2) * w;
						weightSum += 2.0 * w;
					}
					gl_FragColor = vec4(diffuseSum/weightSum, 1.0);
				}`})}getCompositeMaterial(t){return new Fe({defines:{NUM_MIPS:t},uniforms:{blurTexture1:{value:null},blurTexture2:{value:null},blurTexture3:{value:null},blurTexture4:{value:null},blurTexture5:{value:null},bloomStrength:{value:1},bloomFactors:{value:null},bloomTintColors:{value:null},bloomRadius:{value:0}},vertexShader:`varying vec2 vUv;
				void main() {
					vUv = uv;
					gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
				}`,fragmentShader:`varying vec2 vUv;
				uniform sampler2D blurTexture1;
				uniform sampler2D blurTexture2;
				uniform sampler2D blurTexture3;
				uniform sampler2D blurTexture4;
				uniform sampler2D blurTexture5;
				uniform float bloomStrength;
				uniform float bloomRadius;
				uniform float bloomFactors[NUM_MIPS];
				uniform vec3 bloomTintColors[NUM_MIPS];

				float lerpBloomFactor(const in float factor) {
					float mirrorFactor = 1.2 - factor;
					return mix(factor, mirrorFactor, bloomRadius);
				}

				void main() {
					gl_FragColor = bloomStrength * ( lerpBloomFactor(bloomFactors[0]) * vec4(bloomTintColors[0], 1.0) * texture2D(blurTexture1, vUv) +
						lerpBloomFactor(bloomFactors[1]) * vec4(bloomTintColors[1], 1.0) * texture2D(blurTexture2, vUv) +
						lerpBloomFactor(bloomFactors[2]) * vec4(bloomTintColors[2], 1.0) * texture2D(blurTexture3, vUv) +
						lerpBloomFactor(bloomFactors[3]) * vec4(bloomTintColors[3], 1.0) * texture2D(blurTexture4, vUv) +
						lerpBloomFactor(bloomFactors[4]) * vec4(bloomTintColors[4], 1.0) * texture2D(blurTexture5, vUv) );
				}`})}}sa.BlurDirectionX=new bt(1,0);sa.BlurDirectionY=new bt(0,1);const u2={name:"OutputShader",uniforms:{tDiffuse:{value:null},toneMappingExposure:{value:1}},vertexShader:`
		precision highp float;

		uniform mat4 modelViewMatrix;
		uniform mat4 projectionMatrix;

		attribute vec3 position;
		attribute vec2 uv;

		varying vec2 vUv;

		void main() {

			vUv = uv;
			gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );

		}`,fragmentShader:`
	
		precision highp float;

		uniform sampler2D tDiffuse;

		#include <tonemapping_pars_fragment>
		#include <colorspace_pars_fragment>

		varying vec2 vUv;

		void main() {

			gl_FragColor = texture2D( tDiffuse, vUv );

			// tone mapping

			#ifdef LINEAR_TONE_MAPPING

				gl_FragColor.rgb = LinearToneMapping( gl_FragColor.rgb );

			#elif defined( REINHARD_TONE_MAPPING )

				gl_FragColor.rgb = ReinhardToneMapping( gl_FragColor.rgb );

			#elif defined( CINEON_TONE_MAPPING )

				gl_FragColor.rgb = CineonToneMapping( gl_FragColor.rgb );

			#elif defined( ACES_FILMIC_TONE_MAPPING )

				gl_FragColor.rgb = ACESFilmicToneMapping( gl_FragColor.rgb );

			#elif defined( AGX_TONE_MAPPING )

				gl_FragColor.rgb = AgXToneMapping( gl_FragColor.rgb );

			#elif defined( NEUTRAL_TONE_MAPPING )

				gl_FragColor.rgb = NeutralToneMapping( gl_FragColor.rgb );

			#endif

			// color space

			#ifdef SRGB_TRANSFER

				gl_FragColor = sRGBTransferOETF( gl_FragColor );

			#endif

		}`};class Ix extends mo{constructor(){super();const t=u2;this.uniforms=ns.clone(t.uniforms),this.material=new Q0({name:t.name,uniforms:this.uniforms,vertexShader:t.vertexShader,fragmentShader:t.fragmentShader}),this.fsQuad=new Fc(this.material),this._outputColorSpace=null,this._toneMapping=null}render(t,e,n){this.uniforms.tDiffuse.value=n.texture,this.uniforms.toneMappingExposure.value=t.toneMappingExposure,(this._outputColorSpace!==t.outputColorSpace||this._toneMapping!==t.toneMapping)&&(this._outputColorSpace=t.outputColorSpace,this._toneMapping=t.toneMapping,this.material.defines={},fe.getTransfer(this._outputColorSpace)===Ee&&(this.material.defines.SRGB_TRANSFER=""),this._toneMapping===1?this.material.defines.LINEAR_TONE_MAPPING="":this._toneMapping===2?this.material.defines.REINHARD_TONE_MAPPING="":this._toneMapping===3?this.material.defines.CINEON_TONE_MAPPING="":this._toneMapping===4?this.material.defines.ACES_FILMIC_TONE_MAPPING="":this._toneMapping===6?this.material.defines.AGX_TONE_MAPPING="":this._toneMapping===7&&(this.material.defines.NEUTRAL_TONE_MAPPING=""),this.material.needsUpdate=!0),this.renderToScreen===!0?(t.setRenderTarget(null),this.fsQuad.render(t)):(t.setRenderTarget(e),this.clear&&t.clear(t.autoClearColor,t.autoClearDepth,t.autoClearStencil),this.fsQuad.render(t))}dispose(){this.material.dispose(),this.fsQuad.dispose()}}const Zd=new Map;function d2(i,t){const e=t.matte?"1":"0",n=(t.emissive??0).toFixed(2),s=t.vertexColors===!1?"0":"1";return`${i}|m${e}|e${n}|vc${s}`}function le(i,t={}){const e=t.vertexColors!==!1,n=d2(i,t);if(!t.unique){const a=Zd.get(n);if(a)return a}let s;const o=t.emissive??0;if(vf(i)){const a=gf[i],r=!!t.matte,c=i==="BLACK",l=i==="DARK_RED"||i==="RED",u=i==="WHITE",d=i==="LIGHT_BLUISH_GRAY",f=c?"#1B1D22":i==="DARK_RED"?"#8B1D1B":i==="RED"?"#C81E10":u?"#E5E7E9":a,h=c?r?.45:.36:l?r?.58:.52:u?r?.5:.44:d?r?.46:.36:r?.44:.3,p=c?r?.08:.2:l?0:u?r?.04:.08:d?r?.08:.16:r?.1:.28,_=c?.26:l?.54:u?.42:d?.34:r?.36:.22,m=c?.4:l?.05:u?.28:d?.4:.48,g=c?.44:l?.09:u?.26:d?.46:.58,S=i==="DARK_RED"&&o===0;s=new fl({color:new zt(f),roughness:h,metalness:0,clearcoat:p,clearcoatRoughness:_,reflectivity:m,specularIntensity:l?.05:u?.48:.85,specularColor:l?new zt("#b02422"):new zt("#ffffff"),envMapIntensity:g,vertexColors:e,emissive:o>0?new zt(a):S?new zt("#3a0908"):new zt(0),emissiveIntensity:o>0?o:S?.16:0})}else if(X_(i)){const a=_f[i];s=new fl({color:new zt(a.hex),metalness:a.metalness,roughness:Math.max(.22,a.roughness),clearcoat:a.clearcoat*.7,clearcoatRoughness:.18,envMapIntensity:.78,vertexColors:e,emissive:o>0?new zt(a.hex):new zt(0),emissiveIntensity:o})}else{const a=Y_[i];if(o>0)s=new Pn({color:new zt(a.hex),emissive:new zt(a.emitHex),emissiveIntensity:o,roughness:.18,metalness:.02,vertexColors:e});else{const r=i==="TRANS_BLACK";s=new fl({color:new zt(r?"#1C2530":a.hex),roughness:r?.2:Math.max(.1,a.roughness),metalness:.04,clearcoat:r?.45:.65,clearcoatRoughness:r?.16:.1,reflectivity:.7,envMapIntensity:r?.55:.72,transparent:!0,opacity:r?.84:a.opacity,depthWrite:!0,vertexColors:e})}}return t.unique||Zd.set(n,s),s}function wi(i,t=.12){const e=i.length;if(e<=1)return{connected:!0,totalParts:e,componentCount:e,detachedCount:0,detachedBoxes:[]};const n=i.map(r=>r.clone().expandByScalar(t)),s=new Uint8Array(e),o=[];for(let r=0;r<e;r++){if(s[r])continue;const c=[],l=[r];for(s[r]=1;l.length>0;){const u=l.pop();c.push(u);const d=n[u];for(let f=0;f<e;f++)!s[f]&&d.intersectsBox(n[f])&&(s[f]=1,l.push(f))}o.push(c)}o.sort((r,c)=>c.length-r.length);const a=[];for(let r=1;r<o.length;r++)for(const c of o[r])a.push(i[c].clone());return{connected:o.length<=1,totalParts:e,componentCount:o.length,detachedCount:a.length,detachedBoxes:a}}class ue{studScale;detail;studSegments;buckets=new Map;occupiedBottoms=new Set;pendingStuds=[];colorWeights=new Map;partBoxes=[];rngState;tmpMat=new Nt;tmpPos=new D;tmpQuat=new Re;tmpEuler=new en;tmpScale=new D(1,1,1);constructor(t){this.studScale=t.studScale,this.detail=t.detail,this.studSegments=t.studSegments??(t.detail==="hero"?9:6),this.rngState=(t.seed??1337)>>>0}nextTint(){let t=this.rngState+=1831565813;return t=Math.imul(t^t>>>15,t|1),t^=t+Math.imul(t^t>>>7,t|61),.968+((t^t>>>14)>>>0)/4294967296*.064}recordPartBox(t,e){const n=t.computeLocalBox();n.isEmpty()||(n.applyMatrix4(e),this.partBoxes.push(n))}getPartBoxes(t){return t?this.partBoxes.map(e=>e.clone().applyMatrix4(t)):this.partBoxes.map(e=>e.clone())}getPartCount(){return this.partBoxes.length}checkConnectivity(t=.28){return wi(this.partBoxes,t*this.studScale)}resolveBucket(t){let e,n;if(t.materialOverride)e=t.materialOverride,n=t.materialKey??`custom_${e.uuid}`;else{const o=t.matte?"1":"0",a=(t.emissive??0).toFixed(2);n=`${t.color}|m${o}|e${a}`,e=le(t.color,{matte:t.matte,emissive:t.emissive})}t.isEngine&&(n+="|eng");let s=this.buckets.get(n);if(s||(s={material:e,buffer:new ne,isEngine:!!t.isEngine},this.buckets.set(n,s)),vf(t.color)&&!t.isEngine){const o=Le(t.color);this.colorWeights.set(o,(this.colorWeights.get(o)??0)+1)}return{key:n,bucket:s}}makeMatrix(t,e,n,s){return this.tmpPos.set(t*this.studScale,e*_e*this.studScale,n*this.studScale),s?(this.tmpEuler.set(s[0],s[1],s[2],"YXZ"),this.tmpQuat.setFromEuler(this.tmpEuler)):this.tmpQuat.identity(),this.tmpScale.set(this.studScale,this.studScale,this.studScale),this.tmpMat.compose(this.tmpPos,this.tmpQuat,this.tmpScale).clone()}cellKey(t,e,n){return`${t},${e},${n}`}markOccupiedBottom(t,e,n,s,o){const a=Math.round(e*2),r=Math.round(t-(s-1)*.5),c=Math.round(n-(o-1)*.5);for(let l=0;l<Math.round(s);l++)for(let u=0;u<Math.round(o);u++)this.occupiedBottoms.add(this.cellKey(r+l,a,c+u))}isStudOccluded(t,e,n){const s=Math.round(e*2),o=Math.round(t),a=Math.round(n);return this.occupiedBottoms.has(this.cellKey(o,s,a))}queueStudsGrid(t,e,n,s,o,a,r,c,l,u,d,f=1,h=!1){const p=this.detail==="ai"?Math.max(f,2):f,_=Math.max(1,Math.floor(r)),m=Math.max(1,Math.floor(c)),S=!!(d&&(d[0]!==0||d[1]!==0||d[2]!==0))?this.makeMatrix(s,o,a,d):null;for(let x=0;x<_;x+=p)for(let M=0;M<m;M+=p){const I=x-(_-1)*.5,P=M-(m-1)*.5;S?this.pendingStuds.push({matKey:t,mat:e,isEngine:n,gx:I,gyTopPlates:l,gz:P,tint:u,matrix:S,force:!0,radius:ps,height:ms}):this.pendingStuds.push({matKey:t,mat:e,isEngine:n,gx:s+I,gyTopPlates:o+l,gz:a+P,tint:u,matrix:null,force:h,radius:ps,height:ms})}}addBrick(t,e,n,s,o,a,r){const{key:c,bucket:l}=this.resolveBucket(r),u=this.nextTint(),d=new ne,f=this.detail==="hero";sr(d,s,o,a*_e,1,f);const h=this.makeMatrix(t,e,n,r.rot);return l.buffer.appendTransformed(d,h,u),this.recordPartBox(d,h),(!r.rot||r.rot[0]===0&&r.rot[1]===0&&r.rot[2]===0)&&this.markOccupiedBottom(t,e,n,s,o),r.studs!==!1&&this.queueStudsGrid(c,l.material,l.isEngine,t,e,n,s,o,a,u,r.rot,r.studStep??1,!!r.forceStuds),this}addPlate(t,e,n,s,o,a){return this.addBrick(t,e,n,s,o,1,a)}addTile(t,e,n,s,o,a,r=1){return this.addBrick(t,e,n,s,o,r,{...a,studs:!1})}addTiledPanel(t,e,n,s,o,a,r){const c=Math.max(1,r.tileW??2),l=Math.max(1,r.tileD??4),u=r.studRatio??.32,d=r.accentRatio??0;if(this.detail==="ai")return this.addBrick(t,e,n,s,o,a,{...r,studs:u>.2,studStep:2});const f=Math.max(1,Math.round(s/c)),h=Math.max(1,Math.round(o/l)),p=s/f,_=o/h,m=this.makeMatrix(t,e,n,r.rot),g=r.color;for(let S=0;S<f;S++)for(let x=0;x<h;x++){const M=-s*.5+(S+.5)*p,I=-o*.5+(x+.5)*_,P=(S*73+x*151+Math.round(t*7+n*11)&255)/255,U=P<u,w=r.accentColor&&P>1-d?r.accentColor:g,T={...r,color:w,studs:U},{key:A,bucket:b}=this.resolveBucket(T),E=this.nextTint(),y=new ne;sr(y,p,_,a*_e,1,!0);const v=m.clone().multiply(new Nt().makeTranslation(M,0,I));if(b.buffer.appendTransformed(y,v,E),this.recordPartBox(y,v),U){const C=Math.max(1,Math.floor(p)),G=Math.max(1,Math.floor(_));for(let N=0;N<C;N++)for(let R=0;R<G;R++)this.pendingStuds.push({matKey:A,mat:b.material,isEngine:b.isEngine,gx:N-(C-1)*.5,gyTopPlates:a,gz:R-(G-1)*.5,tint:E,matrix:v,force:!0,radius:ps,height:ms})}}return this}addGrille(t,e,n,s,o,a){if(this.addTile(t,e,n,s,o,a,.55),this.detail==="hero"){const r=Math.max(2,Math.min(6,Math.round(o*2.5))),{bucket:c}=this.resolveBucket(a),l=this.nextTint()*.94,u=new ne,d=o*.55/r;for(let h=0;h<r;h++){const p=-o*.42+(h+.5)/r*(o*.84),_=new ne;sr(_,s*.88,d,.45*_e,1,!1,.005);const m=new Nt().makeTranslation(0,.55*_e,p);u.appendTransformed(_,m,1)}const f=this.makeMatrix(t,e,n,a.rot);c.buffer.appendTransformed(u,f,l)}return this}addSlope(t,e,n,s,o,a,r){const c={...r,matte:r.matte??!0},{key:l,bucket:u}=this.resolveBucket(c),d=this.nextTint(),f=new ne,h=r.crestStuds??Math.min(1,o*.45);xf(f,s,o,a*_e,!!r.inverted,1,h);const p=this.makeMatrix(t,e,n,r.rot);if(u.buffer.appendTransformed(f,p,d),this.recordPartBox(f,p),!r.rot&&!r.inverted&&this.markOccupiedBottom(t,e,n,s,o),r.studs===!0){const _=Math.max(1,Math.floor(s)),m=r.inverted?0:o*.5-.5;for(let g=0;g<_;g++)this.pendingStuds.push({matKey:l,mat:u.material,isEngine:u.isEngine,gx:g-(_-1)*.5,gyTopPlates:a,gz:m,tint:d,matrix:p,force:!0,radius:ps,height:ms})}return this}addInvSlope(t,e,n,s,o,a,r){return this.addSlope(t,e,n,s,o,a,{...r,inverted:!0})}addCurvedSlope(t,e,n,s,o,a,r){const{bucket:c}=this.resolveBucket(r),l=this.nextTint(),u=r.segments??(this.detail==="hero"?6:3),d=new ne;q_(d,s,o,a*_e,u,1,!!r.inverted);const f=this.makeMatrix(t,e,n,r.rot);return c.buffer.appendTransformed(d,f,l),this.recordPartBox(d,f),this}addTaperedWedge(t,e,n,s,o,a,r,c,l){const{bucket:u}=this.resolveBucket(l),d=this.nextTint(),f=new ne;$_(f,s,o,a*_e,r*_e,c,(l.yFrontOffsetPlates??0)*_e,1);const h=this.makeMatrix(t,e,n,l.rot);return u.buffer.appendTransformed(f,h,d),this.recordPartBox(f,h),this}addEngineNozzle(t,e,n,s,o,a,r){const c={color:r.outerColor??"DARK_BLUISH_GRAY",materialOverride:r.outerMaterialOverride,materialKey:r.outerMaterialKey,studs:!1},l={color:"GUNMETAL",materialOverride:r.outerMaterialOverride,materialKey:r.outerMaterialKey,studs:!1},u={color:r.coreColor,emissive:r.coreEmissive??2.4,materialOverride:r.coreMaterialOverride,materialKey:r.coreMaterialKey,isEngine:!0,studs:!1},{bucket:d}=this.resolveBucket(c),{bucket:f}=this.resolveBucket(l),{bucket:h}=this.resolveBucket(u),p=new ne,_=new ne,m=new ne,g=r.segments??(this.detail==="hero"?14:8);Z_(p,_,m,s,o,a*_e,this.detail==="hero"?r.ribs??2:0,g,1);const S=this.makeMatrix(t,e,n,r.rot),x=this.nextTint();return d.buffer.appendTransformed(p,S,x),f.buffer.appendTransformed(_,S,.92),h.buffer.appendTransformed(m,S,1),this.recordPartBox(p,S),this}addTurbineIntake(t,e,n,s,o,a,r={}){const c=this.resolveBucket({color:r.outerColor??"DARK_BLUISH_GRAY",studs:!1}).bucket,l=this.resolveBucket({color:r.boreColor??"BLACK",studs:!1}).bucket,u=this.resolveBucket({color:r.vaneColor??"GUNMETAL",studs:!1}).bucket,d=new ne,f=new ne,h=new ne,p=r.segments??(this.detail==="hero"?16:8),_=this.detail==="hero"?r.vanes??6:0;Q_(d,f,h,s,o,a*_e,_,p,1);const m=this.makeMatrix(t,e,n,r.rot),g=this.nextTint();return c.buffer.appendTransformed(d,m,g),l.buffer.appendTransformed(f,m,.88),u.buffer.appendTransformed(h,m,.94),this.recordPartBox(d,m),this}addFramedCanopy(t,e,n,s,o,a,r,c,l){const u={color:l.glassColor??"TRANS_BLACK",materialOverride:l.glassMaterialOverride,materialKey:l.glassMaterialKey,studs:!1},d={color:l.frameColor,studs:!1},{bucket:f}=this.resolveBucket(u),{bucket:h}=this.resolveBucket(d),p=new ne,_=new ne;j_(p,_,s,o,a*_e,r*_e,c,l.frameThick??.24,1);const m=this.makeMatrix(t,e,n,l.rot),g=this.nextTint();return f.buffer.appendTransformed(p,m,1),h.buffer.appendTransformed(_,m,g),this.recordPartBox(_,m),l.interior!==!1&&this.detail==="hero"&&(this.addBrick(t,e+.4,n+c*.16,Math.min(1.6,s*.45),1,Math.max(1.5,a*.45),{color:"DARK_BLUISH_GRAY",rot:l.rot,studs:!1}),this.addDome(t,e+a*.48,n+c*.12,Math.min(.65,s*.2),Math.min(.65,s*.2),{color:l.pilotColor??"ORANGE",rot:l.rot,segments:8,rings:4}),this.addSingleStud(t,e+.8,n-c*.24,{color:"TRANS_LIGHT_BLUE",emissive:1.4,rot:l.rot,radius:.22})),this}addWedge(t,e,n,s,o,a,r,c){const{key:l,bucket:u}=this.resolveBucket(c),d=this.nextTint(),f=new ne,h=c.cutW??1;J_(f,s,o,a*_e,r,h,1);const p=this.makeMatrix(t,e,n,c.rot);if(u.buffer.appendTransformed(f,p,d),this.recordPartBox(f,p),c.studs!==!1){const _=this.detail==="ai"?Math.max(c.studStep??1,2):c.studStep??1,m=Math.max(1,Math.floor(s)),g=Math.max(1,Math.floor(o));for(let S=0;S<g;S+=_){const x=S-(g-1)*.5,M=Math.max(0,Math.min(1,(o*.5-x)/Math.max(.5,o)));let I=-s*.5,P=s*.5;if(r==="L")I=-s*.5+M*(s-h);else if(r==="R")P=s*.5-M*(s-h);else{const U=(s*(1-M)+h*M)*.5;I=-U,P=U}for(let U=0;U<m;U+=_){const w=U-(m-1)*.5;w>=I+.32&&w<=P-.32&&this.pendingStuds.push({matKey:l,mat:u.material,isEngine:u.isEngine,gx:w,gyTopPlates:a,gz:x,tint:d,matrix:p,force:!0,radius:ps,height:ms})}}}return this}addPolygonPlate(t,e,n,s,o,a){const{bucket:r}=this.resolveBucket(a),c=this.nextTint(),l=new ne;Mf(l,s,o*_e,1);const u=this.makeMatrix(t,e,n,a.rot);return r.buffer.appendTransformed(l,u,c),this.recordPartBox(l,u),this}addCylinder(t,e,n,s,o,a,r){const{key:c,bucket:l}=this.resolveBucket(r),u=this.nextTint(),d=r.segments??(this.detail==="hero"?16:10),f=new ne;ys(f,s,o,a*_e,d,1,!0,!0);const h=this.makeMatrix(t,e,n,r.rot);if(l.buffer.appendTransformed(f,h,u),this.recordPartBox(f,h),r.centerStud&&o>=.35&&this.pendingStuds.push({matKey:c,mat:l.material,isEngine:l.isEngine,gx:0,gyTopPlates:a,gz:0,tint:u,matrix:h,force:!0,radius:ps,height:ms}),r.ringStuds&&r.ringStuds>0&&o>=1){const p=o-.52,_=this.detail==="ai"?Math.max(4,Math.floor(r.ringStuds/2)):r.ringStuds;for(let m=0;m<_;m++){const g=m/_*Math.PI*2;this.pendingStuds.push({matKey:c,mat:l.material,isEngine:l.isEngine,gx:Math.cos(g)*p,gyTopPlates:a,gz:Math.sin(g)*p,tint:u,matrix:h,force:!0,radius:ps,height:ms})}}return this}addDome(t,e,n,s,o,a){const{bucket:r}=this.resolveBucket(a),c=this.nextTint(),l=a.segments??(this.detail==="hero"?18:10),u=a.rings??(this.detail==="hero"?7:4),d=new ne;bu(d,s,o,l,u,1,!!a.fullSphere);const f=this.makeMatrix(t,e,n,a.rot);return r.buffer.appendTransformed(d,f,c),this.recordPartBox(d,f),this}addDish(t,e,n,s,o,a){const{bucket:r}=this.resolveBucket(a),c=this.nextTint(),l=a.segments??(this.detail==="hero"?18:10),u=new ne;Sf(u,s,o,l,1);const d=this.makeMatrix(t,e,n,a.rot);return r.buffer.appendTransformed(u,d,c),this.recordPartBox(u,d),this}addBar(t,e,n,s,o,a){const r=a.axis??"z";let c=a.rot?[...a.rot]:[0,0,0],l=t,u=e,d=n;return r==="z"?(c=[c[0]-Math.PI*.5,c[1],c[2]],d+=s*.5):r==="x"?(c=[c[0],c[1],c[2]-Math.PI*.5],l-=s*.5):u-=s*.5/_e,this.addCylinder(l,u,d,o,o,s/_e,{...a,rot:c,segments:a.segments??(this.detail==="hero"?10:6),studs:!1})}addSingleStud(t,e,n,s){const{key:o,bucket:a}=this.resolveBucket(s),r=this.nextTint(),l=!!(s.rot&&(s.rot[0]!==0||s.rot[1]!==0||s.rot[2]!==0))?this.makeMatrix(t,e,n,s.rot):null;return this.pendingStuds.push({matKey:o,mat:a.material,isEngine:a.isEngine,gx:l?0:t,gyTopPlates:l?0:e,gz:l?0:n,tint:r,matrix:l,force:!0,radius:s.radius??ps,height:s.height??ms}),this}toLocalPos(t,e,n){return new D(t*this.studScale,e*_e*this.studScale,n*this.studScale)}getBrickColors(t=[10528169,7106152]){const e=[...this.colorWeights.entries()].sort((n,s)=>s[1]-n[1]).map(([n])=>n);return e.length>0?e.slice(0,6):t}build(t="BrickModel"){for(const s of this.pendingStuds){if(!s.force&&!s.matrix&&this.isStudOccluded(s.gx,s.gyTopPlates,s.gz))continue;const o=this.buckets.get(s.matKey);if(o)if(s.matrix){const a=new ne;Jr(a,s.gx,s.gyTopPlates*_e,s.gz,this.studSegments,1,s.radius,s.height),o.buffer.appendTransformed(a,s.matrix,s.tint)}else Jr(o.buffer,s.gx*this.studScale,s.gyTopPlates*_e*this.studScale,s.gz*this.studScale,this.studSegments,s.tint,s.radius*this.studScale,s.height*this.studScale,.042*this.studScale)}const e=new Xe;e.name=t;const n=[];for(const[s,o]of this.buckets){if(o.buffer.positions.length===0)continue;const a=o.buffer.toBufferGeometry(!0),r=new ve(a,o.material);r.name=`${t}_${s}`,r.castShadow=!o.isEngine,r.receiveShadow=!o.isEngine,e.add(r),o.isEngine&&n.push(r)}return{group:e,engineMeshes:n,brickColors:this.getBrickColors()}}}const wt=2,he=_e*wt,ro=Math.PI/2,jn=Math.PI*2;let Ya=class{constructor(t){this.asm=t}box(t,e,n,s,o,a,r){this.asm.addBrick(t/wt,e/he,n/wt,s/wt,o/wt,a/he,r)}tile(t,e,n,s,o,a,r){this.asm.addBrick(t/wt,e/he,n/wt,s/wt,o/wt,a/he,{...r,studs:!1})}panel(t,e,n,s,o,a,r){this.asm.addTiledPanel(t/wt,e/he,n/wt,s/wt,o/wt,a/he,r)}slope(t,e,n,s,o,a,r){this.asm.addSlope(t/wt,e/he,n/wt,s/wt,o/wt,a/he,{matte:!1,studs:!1,...r})}curve(t,e,n,s,o,a,r){this.asm.addCurvedSlope(t/wt,e/he,n/wt,s/wt,o/wt,a/he,r)}wedge(t,e,n,s,o,a,r,c,l){this.asm.addTaperedWedge(t/wt,e/he,n/wt,s/wt,o/wt,a/he,r/he,c/wt,{...l,yFrontOffsetPlates:(l.yFront??0)/he})}cyl(t,e,n,s,o,a,r){this.asm.addCylinder(t/wt,e/he,n/wt,s/wt,o/wt,a/he,{studs:!1,...r})}cylZ(t,e,n,s,o,a,r){this.cyl(t,e,n,o,a,s,{...r,rot:[-ro,0,0]})}dome(t,e,n,s,o,a){this.asm.addDome(t/wt,e/he,n/wt,s/wt,o/wt,a)}dish(t,e,n,s,o,a){this.asm.addDish(t/wt,e/he,n/wt,s/wt,o/wt,a)}bar(t,e,n,s,o,a){this.asm.addBar(t/wt,e/he,n/wt,s/wt,o/wt,a)}poly(t,e,n,s,o,a){this.asm.addPolygonPlate(t/wt,e/he,n/wt,s.map(([r,c])=>[r/wt,c/wt]),o/he,a)}nozzle(t,e,n,s,o,a,r){this.asm.addEngineNozzle(t/wt,e/he,n/wt,s/wt,o/wt,a/he,r)}grille(t,e,n,s,o,a){this.asm.addGrille(t/wt,e/he,n/wt,s/wt,o/wt,a)}stud(t,e,n,s){this.asm.addSingleStud(t/wt,e/he,n/wt,s)}radial(t,e,n,s,o,a,r){const c=Math.cos(t)*e,l=Math.sin(t)*e;this.asm.addBrick(c/wt,l/he,s/wt,o/wt,a/wt,(n-e)/he,{studs:!1,...r,rot:[0,0,t-ro]})}};function El(i,t){const e=i.build(`Sub_${t.id}`);return e.group.position.copy(t.localPos),{id:t.id,name:t.name,kind:t.kind,faction:"light",parentId:t.parentId,mesh:e.group,localPosition:t.localPos.clone(),worldPosition:t.localPos.clone(),radius:t.radius,hp:t.hp,maxHp:t.hp,destroyed:!1,brickColors:e.brickColors,muzzleOffset:t.muzzleOffset?.clone(),beaconMaterial:t.beaconMaterial}}const ce={color:"WHITE"},oe={color:"LIGHT_BLUISH_GRAY"},fn={color:"DARK_BLUISH_GRAY"},Bn={color:"DARK_TURQUOISE"},pi={color:"BRIGHT_LIGHT_ORANGE"},Al={color:"GUNMETAL"},Qd=-132,No=-106,Lr=-94,Pr=-90,ge=-26,kn=8,Ir=92,Rl=94,Jn=120,h2=132,bl=16,Dr=14,jd=4,Js=24,Vn=22,Cl=6,mi=13.5,ze=17,Tn=58,ti=50,Fo=10,ei=14.6,wl=30,Ui=26,nn=10,Ls=86,Bi=-12,ni=0,Ll=[-62,-2];function f2(i,t){const e=new ue({studScale:wt,detail:"hero",seed:4401,studSegments:6}),n=new Ya(e),s=[],o=le("TRANS_LIGHT_BLUE",{emissive:1.6,unique:!0}),a=le("TRANS_LIGHT_BLUE",{emissive:.75,unique:!0}),r=le("TRANS_LIGHT_BLUE",{emissive:.12,unique:!0}),c=le("TRANS_LIGHT_BLUE",{emissive:3,unique:!0});s.push(o,a,r,c),r.color.set("#86BACB"),r.roughness=.14,r.metalness=.12;const l={color:"TRANS_LIGHT_BLUE",materialOverride:o,materialKey:"aur_car_glow",studs:!1},u={color:"TRANS_LIGHT_BLUE",materialOverride:a,materialKey:"aur_car_soft",studs:!1},d={color:"TRANS_LIGHT_BLUE",materialOverride:r,materialKey:"aur_car_glass",studs:!1},f=(y,v,C,G,N,R,L,F=oe)=>{const Y=v-y,H=(y+v)/2,k=-G/2+N,z=G/2-N;n.box(0,k,H,C,Y,z-k,{...L,studs:!1}),n.box(0,z,H,C-2*N,Y,N,{...R,studs:!1}),n.box(0,-G/2,H,C-2*N,Y,N,{...F,studs:!1});for(const q of[-1,1]){const J=[0,-q*ro,0];n.slope(q*(C/2-N/2),z,H,Y,N,N,{...R,rot:J,crestStuds:.02}),n.slope(q*(C/2-N/2),k-N,H,Y,N,N,{...F,rot:J,crestStuds:.02,inverted:!0})}};{const y=mi-.4,v=No-Qd,C=R=>y*Math.sqrt(Math.max(0,1-R*R)),G=[[0,.1,"white"],[.1,.27,"glass"],[.27,.31,"rib"],[.31,.48,"glass"],[.48,.52,"rib"],[.52,.68,"glass"],[.68,.72,"rib"],[.72,.84,"glass"]];for(const[R,L,F]of G){const Y=No-R*v,H=(L-R)*v,k=F==="rib"?.4:0;n.cylZ(0,0,Y,H,C(R)+k,C(L)+k,{...F==="glass"?d:ce,segments:28})}for(let R=0;R<8;R++){const L=R/8*jn+jn/16;for(const[F,Y]of[[.1,.27],[.31,.48],[.52,.68]]){const H=(F+Y)/2,k=C(H)-.2;n.radial(L,k,k+.6,No-H*v,.7,(Y-F)*v+.4,ce)}}const N=No-.84*v;n.dome(0,0,N,C(.84)+.3,.16*v,{...ce,rot:[-ro,0,0],segments:28,rings:5}),n.cylZ(0,0,Qd+1.4,1.2,1.8,1.1,{...pi,segments:12}),n.cylZ(0,0,Lr,Lr-No+.4,mi,mi,{...ce,segments:28}),n.cylZ(0,0,Lr-3,3.2,mi+.35,mi+.35,{...Bn,segments:28}),n.cylZ(0,0,No+1.2,1.2,mi+.35,mi+.35,{...oe,segments:28});for(let R=0;R<24;R++){const L=R/24*jn;n.radial(L,mi-.3,mi+.25,Lr-7.4,1.6,1.8,l)}n.cylZ(0,0,Pr+2,6,10.2,mi-.2,{...oe,segments:28});for(const R of[-1,1])n.radial(R>0?.35:Math.PI-.35,mi-.3,mi+.3,Lr-9.6,3.6,2.2,pi)}for(let y=Pr;y<kn+2;y+=10){const v=Math.min(kn+2,y+10),C=Math.round((y-Pr)/10)%4===1;f(y,v,bl,Dr,jd,ce,C?Bn:oe)}for(const y of[-1,1])for(let v=Pr+2;v<kn-2;v+=5)v>ge-12&&v<ge+9||Math.abs(v+2.5-Ll[0])<5||Math.abs(v+2.5-Ll[1])<5||n.tile(y*(bl/2+.2),.8,v+2.5,.4,3.4,1,l);for(let y=Pr+2;y<kn-2;y+=6)y>ge-12&&y<ge+9||n.tile(0,Dr/2,y+3,3.2,5.6,.6,Math.round(y/6)&1?Bn:oe);n.cylZ(0,0,ge-8,2.4,13.2,13.2,{...fn,segments:28}),n.cylZ(0,0,ge+10.4,2.4,13.2,13.2,{...fn,segments:28}),n.cylZ(0,0,ge-10.4,2,11,11,{...oe,segments:28}),n.cylZ(0,0,ge+12.4,2,11,11,{...oe,segments:28}),f(kn-4,kn-2,bl+3,Dr+3,jd+.5,ce,oe),f(kn-2,kn,Js-3,Vn-3,Cl-.5,oe,oe);for(let y=kn;y<Ir-.01;y+=12){const v=Math.min(Ir,y+12),C=Math.round((y-kn)/12)%4===0;f(y,v,Js,Vn,Cl,ce,C?Bn:oe)}for(const y of[-1,1])n.panel(y*3.8,Vn/2,14,4.4,24,.8,{...ce,tileW:2,tileD:3,studRatio:.3,accentColor:"LIGHT_BLUISH_GRAY",accentRatio:.25}),n.panel(y*3.8,Vn/2,72,4.4,36,.8,{...ce,tileW:2,tileD:3,studRatio:.3,accentColor:"LIGHT_BLUISH_GRAY",accentRatio:.25});n.box(0,Vn/2,46,3,88,1.6,{...oe,studs:!1}),n.tile(0,Vn/2+1.6,46,1.6,86,.4,Bn);for(const y of[-1,1]){for(let v=kn+2;v<Ir-2;v+=5)n.tile(y*(Js/2+.2),2.4,v+2.5,.4,3.4,1.1,l);n.tile(y*(Js/2+.2),.2,kn+8,.4,14,1.2,pi);for(let v=kn+4;v<Ir-4;v+=14)n.grille(y*(Js/2-Cl-1.5),Vn/2,v+8,2.6,6,fn)}for(let y=kn+4;y<Ir-4;y+=8)n.box(0,-Vn/2-1.6,y+4,6,7.2,1.6,{...fn,studs:!1}),n.grille(0,-Vn/2-2,y+4,4,5,oe);n.dome(0,-Vn/2-1.6,50,4.6,3.6,{...ce,rot:[Math.PI,0,0],segments:18,rings:5}),n.cyl(0,-Vn/2-1.6-3.6,50,1,.6,1.2,{...l,rot:[Math.PI,0,0],segments:10});const h=nn+36;for(const y of[-1,1]){const v=y*wl,C=Ls-nn,G=(nn+Ls)/2,N=3,R=Bi+1.6,L=ni-1.6,F=Ui-2*N;n.box(v,Bi,G,Ui,C,1.6,{...oe,studs:!1}),n.box(v,L,G,Ui,C,1.6,{...ce,studs:!1});for(const Y of[-1,1]){const H=Y===y;n.box(v+Y*(Ui/2-N/2),R,G,N,C,L-R,{...H?ce:oe,studs:!1})}n.box(v,R,(h+Ls)/2,F,Ls-h,L-R,{...oe,studs:!1}),n.tile(v,R+.3,h-.3,F-.4,.6,L-R-.6,u);for(const Y of[-7,0,7])n.tile(v+Y,L-.5,(nn+h)/2,1.4,h-nn-4,.5,l);n.tile(v,R,(nn+h)/2,F,h-nn,.3,fn);for(const Y of[-3.5,3.5])n.tile(v+Y,R+.3,(nn+h)/2,.5,h-nn-2,.2,pi);for(const[Y,H]of[[-6.5,nn+14],[6.5,nn+24]])n.wedge(v+Y,R+.3,H,4.4,1.2,2.4,1,7,{...ce}),n.tile(v+Y,R+.3,H+2.6,7,2.4,.8,oe);n.box(v,Bi,nn-3,Ui-2,6,1.2,{...oe,studs:!1});for(const Y of[-8,-4,0,4,8])n.tile(v+Y,Bi+1.2,nn-3,1.6,4,.2,pi);n.slope(v,L,nn-2.5,Ui,5,1.6,{...ce,crestStuds:.4}),n.tile(v,ni,nn+1,Ui,2,.4,Bn),n.tile(v,ni,G+3,12,C-10,.4,fn);for(let Y=nn+8;Y<Ls-6;Y+=8){n.tile(v,ni+.4,Y,.8,4,.2,ce);for(const H of[-5.6,5.6])n.stud(v+H,ni+.4,Y,{...l,radius:.32})}n.panel(v+y*9.5,ni,G+6,6,C-24,.8,{...ce,tileW:3,tileD:4,studRatio:.45,accentColor:"LIGHT_BLUISH_GRAY",accentRatio:.3}),n.panel(v-y*9.5,ni,G+6,6,C-24,.8,{...oe,tileW:3,tileD:4,studRatio:.45}),n.tile(v+y*(Ui/2+.2),Bi+2.4,G,.4,C-4,2,Bn);for(let Y=nn+4;Y<Ls-4;Y+=4)n.tile(v+y*(Ui/2+.2),Bi+6.2,Y+2,.4,2.2,1,l);n.tile(v+y*(Ui/2-3),ni,nn+5,4,5,.4,pi);for(const Y of[-7,7])n.tile(v+Y,Bi-.4,G+4,4,C-16,.4,fn);n.tile(v,Bi-.4,G+4,1.6,C-12,.4,Bn);for(let Y=nn+10;Y<Ls-8;Y+=16)n.box(v+y*2,Bi-1.2,Y,3,5,.8,{...oe,studs:!1});n.curve(v,Bi,Ls+3,Ui,6,ni-Bi,{...ce,rot:[0,Math.PI,0]});for(const Y of[24,52,78])n.box(y*(Js/2+2.5),-8,Y,5.4,8,5,{...fn,studs:!1}),n.tile(y*(Js/2+2.5),-3,Y,3,6,.4,pi)}{n.cylZ(0,0,Rl+4,10,ze,13,{...oe,segments:28}),n.cylZ(0,0,Jn,Jn-Rl-4,ze,ze,{...ce,segments:28}),n.cylZ(0,0,Rl+12,3,ze+.4,ze+.4,{...Bn,segments:28}),n.cylZ(0,0,Jn-2,1.4,ze+.4,ze+.4,{...oe,segments:28}),n.cylZ(0,0,Jn+1.2,1.2,ze-1,ze-.6,{...fn,segments:28});for(let v=0;v<12;v++){const C=v/12*jn;v%3!==0&&n.radial(C,ze-.3,ze+.5,Jn-9,2.2,8,v%2?oe:fn)}for(let v=0;v<4;v++){const C=jn/8+v/4*jn;n.radial(C,ze-.5,ze+4,Jn-10,1.4,18,ce),n.radial(C,ze+4,ze+8,Jn-8,1.4,13,ce),n.radial(C,ze+8,ze+11,Jn-6,1.4,8,oe),n.radial(C,ze+11,ze+11.8,Jn-6,1.6,8,Bn),n.radial(C,ze+8.2,ze+10.6,Jn-2.8,1.7,1.4,pi)}const y=[[0,0,6.6]];for(let v=0;v<4;v++){const C=jn/8+v/4*jn;y.push([Math.cos(C)*10.4,Math.sin(C)*10.4,5.2])}for(const[v,C,G]of y)n.cylZ(v,C,Jn+2.6,2,G+.7,G+.7,{...oe,segments:18}),n.nozzle(v,C,Jn+1.8,G*.84,G,h2-Jn-1.8,{outerColor:"WHITE",coreColor:"TRANS_LIGHT_BLUE",coreMaterialOverride:c,coreMaterialKey:"aur_car_engine",ribs:2,segments:18});for(const[v,C,G]of[[-2.4,102,8],[0,106,12],[2.4,110,6]])n.bar(v,ze-.4+G/2,C,G,.32,{...oe,axis:"y"})}const p=new ue({studScale:wt,detail:"hero",seed:4402,studSegments:6}),_=new Ya(p);{_.cylZ(0,0,ge+7.6,15.2,ei,ei,{...oe,segments:28}),_.cylZ(0,0,ge+1.6,3.2,ei+.6,ei+.6,{...Bn,segments:28});for(let R=0;R<16;R++){const L=R/16*jn;_.radial(L,ei-.2,ei+.6,ge-5,2.2,3,R%2?ce:fn),_.radial(L,ei-.2,ei+.6,ge+5,2.2,3,R%2?ce:fn)}const y=48,v=2*Tn*Math.sin(Math.PI/y)+.25,C=108*Math.sin(Math.PI/y)*.62,G=ge-Fo/2,N=ge+Fo/2;for(let R=0;R<y;R++){const L=R/y*jn,F=R%6===3;_.radial(L,ti,ti+1.4,ge,v,Fo+.8,oe),_.radial(L,ti+1.4,Tn-1.6,ge,v,Fo,F?oe:ce);{const Y=Math.cos(L)*(Tn-1.6),H=Math.sin(L)*(Tn-1.6),k={...ce,matte:!1,studs:!1,crestStuds:.5/wt};p.addSlope(Y/wt,H/he,(ge-3.4)/wt,v/wt,3.2/wt,1.6/he,{...k,rot:[0,0,L-ro]}),p.addSlope(Y/wt,H/he,(ge+3.4)/wt,v/wt,3.2/wt,1.6/he,{...k,rot:[0,Math.PI,ro-L]})}_.radial(L,Tn-1.6,Tn,ge,v,3.6,R%12===9?pi:Bn);for(const Y of[G-.25,N+.25])_.radial(L,53.4,55,Y,C,.5,F?Bn:l),_.radial(L,Tn-1.2,Tn-.2,Y,v,.5,oe);if(F&&(_.radial(L,Tn-.4,Tn+1.8,ge,v*.85,Fo*.72,oe),_.radial(L,Tn+1.8,Tn+2.4,ge,v*.6,Fo*.4,fn),_.radial(L,Tn+1.8,Tn+2.2,ge-2.9,v*.7,.8,pi)),!F&&R%12!==0){const Y=2*ti*Math.sin(Math.PI/y)*.6;_.radial(L,ti-.3,ti+.1,ge,Y,2.2,l)}for(const Y of[-3.4,3.4])_.radial(L,ti-.4,ti+.1,ge+Y,v*.98,1,ce)}for(let R=0;R<4;R++){const L=jn/8+R/4*jn;_.radial(L,ei-.5,ti+.5,ge-1.6,2.4,2.2,oe),_.radial(L,ei-.5,ti+.5,ge+1.6,2.4,2.2,oe),_.radial(L,ei+2,ti-2,ge,1,1,l);for(const F of[22,40])_.radial(L,F,F+1.2,ge,2.8,5.4,fn);_.radial(L,29,34.5,ge,5.4,6.8,ce),_.radial(L,30.4,33.2,ge-3.5,3.4,.4,l),_.radial(L,ei-.2,ei+3,ge,5.6,7,fn),_.radial(L,ti-3,ti+.2,ge,5.6,7,fn)}}const m=p.build("AuroraCarrier_HabitatRing"),g=new Xe;g.name="AuroraCarrier_RingPivot",g.add(m.group);const S=e.build("AuroraCarrier"),x=S.group;x.add(g);const M=[],I=[],P=[],U=(y,v)=>{x.add(v.mesh),M.push(v),v.mesh.updateMatrix(),P.push(...y.getPartBoxes(v.mesh.matrix))};{const y=le("TRANS_LIGHT_BLUE",{emissive:2,unique:!0});s.push(y);const v={color:"TRANS_LIGHT_BLUE",materialOverride:y,materialKey:"aur_car_bridge",studs:!1},C=new ue({studScale:wt,detail:"hero",seed:4410,studSegments:6}),G=new Ya(C);G.box(0,0,2,14,30,2,{...oe,studs:!1}),G.box(0,2,3,11,24,5,{...ce,studs:!1}),G.slope(0,2,-11.5,11,5,5,{...ce,crestStuds:.1}),G.box(0,7,4,9.6,20,5,{...ce,studs:!1}),G.slope(0,7,-8.5,9.6,5,5,{...ce,crestStuds:.1}),G.box(0,12,5,8.2,16,5,{...oe,studs:!1}),G.slope(0,12,-5.5,8.2,5,5,{...oe,crestStuds:.1}),G.box(0,17,5,6,10,2,{...fn,studs:!1});for(const R of[-1,1])G.tile(R*5.7,3.4,3,.4,20,1.2,Bn),G.tile(R*4,13.6,6,.4,12,.9,l);G.box(0,19,4,17,12,6,{...ce,studs:!1}),G.curve(0,19,-3.5,17,3,6,{...ce,segments:4}),G.tile(0,20.6,-5.2,14.4,.6,2,v);for(const R of[-1,1])G.tile(R*8.7,20.6,3,.4,10,2,v),G.tile(R*8.7,23.6,4,.5,11,.8,Bn);G.tile(0,20.6,10.2,12,.4,2,v),G.box(0,25,4,15,10,.8,{...oe,studs:!0,studStep:1}),G.tile(0,25.8,0,15,1.6,.4,pi),G.bar(-3.2,25.8+5,6,10,.32,{...oe,axis:"y"}),G.bar(-3.2,25.8+7,6,4,.22,{...oe,axis:"x"}),G.bar(3,25.8+3,7,6,.32,{...oe,axis:"y"}),G.dish(.5,25.8,4,2.6,.9,{...ce,rot:[-.5,0,0],segments:12});const N=El(C,{id:`${i}_bridge`,name:`${t} Conning Tower`,kind:"bridge",parentId:i,localPos:new D(0,Vn/2,32),radius:20,hp:820,beaconMaterial:y});U(C,N)}Ll.forEach((y,v)=>{const C=le("MEDIUM_AZURE",{emissive:1.8,unique:!0});C.color.set("#1FB5A4"),C.emissive.set("#20E8C4"),s.push(C);const G={color:"MEDIUM_AZURE",materialOverride:C,materialKey:`aur_car_teal_${v}`,studs:!1},N=12,R=new ue({studScale:wt,detail:"hero",seed:4420+v,studSegments:6}),L=20,F=2*9.8*Math.sin(Math.PI/L)+.3,Y=2*12.4*Math.sin(Math.PI/L)+.3,H=2*13.4*Math.sin(Math.PI/L)+.3,k=(q,J,j,rt,ft,vt,dt)=>{R.addBrick(Math.cos(q)*J/wt,(Math.sin(q)*J-N)/he,vt/wt,rt/wt,ft/wt,(j-J)/he,{studs:!1,...dt,rot:[0,0,q-ro]})};for(let q=0;q<L;q++){const J=q/L*jn+Math.PI/L;k(J,8.2,9.8,F,7.6,0,fn),k(J,9.8,12.4,Y,3.8,0,G);for(const j of[-2.9,2.9])k(J,9.6,13.4,H,2,j,q%5===2&&j<0?pi:ce)}for(const q of[.25,.75,1.25,1.75]){const J=q*Math.PI;k(J,12.2,15,2.2,2.2,0,oe),k(J,15,16.2,1.5,1.5,0,G)}const z=El(R,{id:`${i}_shield_${v}`,name:`${t} Shield Emitter #${v+1}`,kind:"shield_dome",parentId:i,localPos:new D(0,N,y),radius:15,hp:500,beaconMaterial:C});U(R,z)}),[[0,Dr/2,-80,!1],[0,-Dr/2,-80,!0],[-8.6,Vn/2,62,!1],[8.6,Vn/2,62,!1],[-38,ni,24,!1],[wl+8,ni,24,!1],[-38,ni,72,!1],[wl+8,ni,72,!1]].forEach(([y,v,C,G],N)=>{const R=new ue({studScale:wt,detail:"hero",seed:4430+N,studSegments:6}),L=new Ya(R);L.cyl(0,0,0,3.4,3.2,1.2,{...ce,segments:14}),L.cyl(0,1,0,3.5,3.5,.4,{...Al,segments:14}),L.dome(0,1.4,.4,2.8,2.5,{...ce,segments:14,rings:4}),L.box(0,1.6,-1.6,3.6,2.4,1.8,{...ce,studs:!1}),L.bar(-.9,2.2,-4.6,6.5,.36,{...Al,axis:"z"}),L.bar(.9,2.2,-4.6,6.5,.36,{...Al,axis:"z"});const F=new D(y,v,C),Y=new D(0,G?-2.2:2.2,-8),H=El(R,{id:`${i}_turret_${N}`,name:`${t} Battery #${N+1}`,kind:"turret",parentId:i,localPos:F,radius:7,hp:320,muzzleOffset:Y});G&&(H.mesh.rotation.z=Math.PI),U(R,H),I.push(F.clone().add(Y))}),g.updateMatrix();const T=[...e.getPartBoxes(),...p.getPartBoxes(g.matrix),...P],A=wi(T,.3*wt);x.userData.brickPartCount=A.totalParts,x.userData.brickConnectivity=A,A.connected||console.warn(`[aurora-carrier] ${A.detachedCount} detached part(s) across ${A.componentCount} components`,A.detachedBoxes.slice(0,6).map(y=>y.getCenter(new D).toArray().map(v=>v.toFixed(1)).join(","))),x.updateMatrixWorld(!0);const b=new cn().setFromObject(x),E=new D(Math.max(Math.abs(b.min.x),Math.abs(b.max.x)),Math.max(Math.abs(b.min.y),Math.abs(b.max.y)),Math.max(Math.abs(b.min.z),Math.abs(b.max.z)));return E.x=Math.max(E.x,Tn+2.4),E.y=Math.max(E.y,Tn+2.4),{id:i,name:t,type:"carrier",faction:"light",root:x,subsystems:M,turretMuzzles:I,engineMeshes:S.engineMeshes,halfExtents:E,boundingRadius:Math.ceil(E.length()),hp:3800,maxHp:3800,shields:2200,maxShields:2200,destroyed:!1,brickColors:S.brickColors,updateAnimation:(y,v)=>{g.rotation.z=v*.07,c.emissiveIntensity=2.8+Math.sin(v*4.5)*.25,o.emissiveIntensity=1.55+Math.sin(v*1.3)*.12;for(const C of M)!C.destroyed&&C.beaconMaterial&&(C.beaconMaterial.emissiveIntensity=1.8+Math.sin(v*3.2+C.localPosition.z*.1)*.4)},dispose:()=>{x.traverse(y=>{y instanceof ve&&y.geometry.dispose()});for(const y of s)y.dispose()}}}const Wt=2.5,Ka=-20;class Xa{constructor(t,e){this.a=t,this.yo=e}o(t,e){return{color:t,studs:!1,matte:!1,...e}}box(t,e,n,s,o,a,r,c){this.a.addBrick(t/Wt,e+this.yo,n/Wt,s/Wt,o/Wt,a,this.o(r,c))}studded(t,e,n,s,o,a,r,c){this.a.addBrick(t/Wt,e+this.yo,n/Wt,s/Wt,o/Wt,a,this.o(r,{studs:!0,...c}))}poly(t,e,n,s,o,a,r){this.a.addPolygonPlate(t/Wt,e+this.yo,n/Wt,s.map(([c,l])=>[c/Wt,l/Wt]),o,this.o(a,r))}profile(t,e,n,s,o,a,r){this.a.addPolygonPlate((t+o/2)/Wt,e+this.yo,n/Wt,s.map(([c,l])=>[c/Wt,l/Wt]),o,{...this.o(a,r),rot:[0,0,Math.PI*.5]})}slope(t,e,n,s,o,a,r,c){this.a.addSlope(t/Wt,e+this.yo,n/Wt,s/Wt,o/Wt,a,{...this.o(r,c),crestStuds:c?.crestStuds??.12})}taper(t,e,n,s,o,a,r,c,l,u){this.a.addTaperedWedge(t/Wt,e+this.yo,n/Wt,s/Wt,o/Wt,a,r,c/Wt,{...this.o(l,u),yFrontOffsetPlates:u?.yFront??0})}barZ(t,e,n,s,o,a,r){const c=Math.abs(s-n);this.a.addBar(t/Wt,e+this.yo,(n+s)/2/Wt,c/Wt,o/Wt,{...this.o(a,r),axis:"z",segments:r?.segments})}barX(t,e,n,s,o,a,r){const c=Math.abs(e-t);this.a.addBar((t+e)/2/Wt,n+this.yo,s/Wt,c/Wt,o/Wt,{...this.o(a,r),axis:"x",segments:r?.segments})}mast(t,e,n,s,o,a,r){this.a.addBar(t/Wt,e+s/2+this.yo,n/Wt,s/Wt,o/Wt,{...this.o(a,r),axis:"y",segments:r?.segments??6})}cyl(t,e,n,s,o,a,r,c){this.a.addCylinder(t/Wt,e+this.yo,n/Wt,s/Wt,o/Wt,a,{...this.o(r,c),segments:c?.segments})}cylZ(t,e,n,s,o,a,r,c,l){this.a.addCylinder(t/Wt,e+this.yo,n/Wt,s/Wt,o/Wt,a,{...this.o(c,l),rot:[r*Math.PI*.5,0,0],segments:l?.segments})}grille(t,e,n,s,o,a,r){this.a.addGrille(t/Wt,e+this.yo,n/Wt,s/Wt,o/Wt,this.o(a,r))}nozzle(t,e,n,s,o,a,r){this.a.addEngineNozzle(t/Wt,e+this.yo,n/Wt,s/Wt,o/Wt,a,{outerColor:r.outer,coreColor:"TRANS_ORANGE",coreMaterialOverride:r.core,coreMaterialKey:r.coreKey,segments:r.segments??14,ribs:r.ribs??2})}}function vn(i,t,e,n){const s=t[0]-i[0],o=t[1]-i[1],a=Math.hypot(s,o)||1;let r=o/a,c=-s/a;return(n[0]-i[0])*r+(n[1]-i[1])*c<0&&(r=-r,c=-c),[i,t,[t[0]+r*e,t[1]+c*e],[i[0]+r*e,i[1]+c*e]]}function Yi(i,t,e,n=.35,s=.5){return[[0,-t],[i,-t*n],[i,e*s],[0,e],[-i,e*s],[-i,-t*n]]}function Go(i){const t=[];for(let e=0;e<6;e++){const n=e/6*Math.PI*2;t.push([Math.sin(n)*i,-Math.cos(n)*i])}return t}function Pl(i,t){const e=i.build(`Sub_${t.id}`);e.group.position.copy(t.localPos);const n=i.checkConnectivity();return n.connected||console.warn(`[dreadnought] subsystem ${t.id} has ${n.detachedCount} detached parts`),{id:t.id,name:t.name,kind:t.kind,faction:"dark",parentId:t.parentId,mesh:e.group,localPosition:t.localPos.clone(),worldPosition:t.localPos.clone(),radius:t.radius,hp:t.hp,maxHp:t.hp,destroyed:!1,brickColors:e.brickColors,muzzleOffset:t.muzzleOffset?.clone(),beaconMaterial:t.beaconMaterial}}const Ki=52.5,xn=140;function p2(i,t){const e=new ue({studScale:Wt,detail:"hero",seed:4401,studSegments:6}),n=new Xa(e,Ka),s=le("TRANS_ORANGE",{emissive:2.6,unique:!0}),o=le("TRANS_ORANGE",{emissive:1.5,unique:!0}),a=[0,1,2].map(()=>le("TRANS_ORANGE",{emissive:1.4,unique:!0})),r=[s,o,...a],c=v=>({materialOverride:a[v%3],materialKey:`dn_win_${v%3}`}),l={materialOverride:o,materialKey:"dn_muzzle"},u=(v,C,G,N,R,L,F,Y=1)=>{const H=Math.hypot(C,G-N),k=Math.atan2(G-N,C);for(const z of[-1,1]){const q=z*(G-N)/H,J=-C/H;for(let j=L;j<Math.min(Y,1-L*.5);j+=L){const rt=v+z*C*(1-j)+q*.15,ft=G+(N-G)*j+J*.15;n.box(rt,R,ft,1.3,.5,.9,"TRANS_ORANGE",{...c(F),rot:[0,-z*k,0]})}}},d=[{y0:-25,h:4,hw:8,tip:-100,sh:-40,color:"DARK_BLUISH_GRAY"},{y0:-21,h:6,hw:14,tip:-107,sh:-48,color:"BLACK"},{y0:-15,h:7,hw:19.5,tip:-114,sh:-56,color:"BLACK"},{y0:-8,h:7,hw:22.5,tip:-121,sh:-62,color:"BLACK"},{y0:-1,h:2.5,hw:20.5,tip:-123,sh:-63,color:"BLACK"},{y0:1.5,h:6.5,hw:22.5,tip:-127,sh:-64,color:"BLACK"},{y0:8,h:6,hw:19,tip:-134,sh:-68,color:"BLACK"},{y0:14,h:5,hw:15,tip:-141,sh:-72,color:"DARK_BLUISH_GRAY"},{y0:19,h:4,hw:11,tip:-148,sh:-76,color:"DARK_BLUISH_GRAY"}],f=v=>v===0?134:xn,h=24,p=23,_=9,m=4,g=3,S=-54,x=2.6,M=[];for(let v=10;S+v*x<132;v+=11)M.push(S+v*x);for(const v of[-1,1]){const C=v*Ki;d.forEach((N,R)=>{const L=f(R);n.poly(C,N.y0,0,[[-N.hw,N.sh],[N.hw,N.sh],[.6,N.tip],[-.6,N.tip]],N.h,N.color);let F=N.sh,Y=!0;for(;F<L-.5;){const H=Math.min(Y&&R%2===1?h*.5:h,L-F);n.box(C,N.y0,F+H/2+.1,N.hw*2,H-.2,N.h,N.color),F+=H,Y=!1}}),n.profile(C,-25,0,[[0,-100],[48,-148],[48,-139],[0,-91]],2.6,"BLACK"),n.profile(C,-25,0,[[0,-100.6],[48,-148.6],[48,-146.4],[0,-98.4]],1.4,"LIGHT_BLUISH_GRAY"),n.profile(C,-25,0,[[0,-86],[0,130],[-4,120],[-6.5,76],[-6.5,0],[-3.5,-54]],10,"BLACK"),n.profile(C,-25,0,[[0,-44],[0,108],[-6,96],[-10.5,56],[-10.5,18],[-7,-16]],4.6,"DARK_BLUISH_GRAY");const G=[{lower:5,upper:6,inv:!1,color:"BLACK",inset:1.3},{lower:6,upper:7,inv:!1,color:"DARK_BLUISH_GRAY",inset:0},{lower:3,upper:2,inv:!0,color:"BLACK",inset:1.2},{lower:2,upper:1,inv:!0,color:"BLACK",inset:0},{lower:1,upper:0,inv:!0,color:"DARK_BLUISH_GRAY",inset:0}];for(const N of G){const R=d[N.lower],L=d[N.upper],F=R.hw-N.inset,Y=L.hw,H=Math.max(R.sh,L.sh)+1,k=Math.min(f(N.lower),f(N.upper));for(const z of[-1,1]){let q=H;for(;q<k-1;){const J=Math.min(20,k-q),j=C+z*(F+Y)/2;N.inv?n.slope(j,L.y0,q+J/2,J-.2,F-Y,L.h,N.color,{rot:[0,-z*Math.PI*.5,0],inverted:!0}):n.slope(j,R.y0+R.h,q+J/2,J-.2,F-Y,L.h,N.color,{rot:[0,-z*Math.PI*.5,0]}),q+=J}}}{const N=d[5],R=d[3];for(const L of[-1,1]){let F=N.sh+1;for(;F<xn-1;){const Y=Math.min(16,xn-F);n.box(C+L*(N.hw-.65),N.y0+N.h,F+Y/2,1.3,Y-.25,.6,"LIGHT_BLUISH_GRAY"),n.box(C+L*(R.hw-.6),R.y0-.6,F+Y/2,1.2,Y-.25,.6,"DARK_BLUISH_GRAY"),F+=Y}}for(const L of[5,8]){const F=d[L];for(const Y of[-1,1]){const H=[Y*F.hw,F.sh],k=[Y*.6,F.tip];n.poly(C,F.y0+F.h,0,vn(H,k,1.3,[0,F.sh]),.6,"LIGHT_BLUISH_GRAY")}}}{const N=d[5],R=d[3],L=d[4];u(C,N.hw,N.sh,N.tip,4.2,.028,0,.62),u(C,R.hw,R.sh,R.tip,-5.2,.03,1,.55);for(const F of[-1,1]){const Y=[F*L.hw,L.sh],H=[F*(L.hw+(.6-L.hw)*.7),L.sh+(L.tip-L.sh)*.7];n.poly(C,L.y0,0,vn(Y,H,-.9,[0,L.sh]),L.h,"DARK_RED");for(const k of[3,2]){const z=d[k];n.poly(C,z.y0-.6,0,vn([F*z.hw,z.sh],[F*.6,z.tip],1.2,[0,z.sh]),.6,"DARK_BLUISH_GRAY")}}}{const N=d[4];for(const R of[-1,1]){let L=N.sh+2;for(;L<xn-1;){const F=Math.min(18,xn-L);n.box(C+R*(N.hw+.45),N.y0,L+F/2,.9,F-.4,N.h,"DARK_RED"),L+=F}}}for(const N of[-1,1]){const R=C+N*22.5,L=F=>N===-v&&(F>-62&&F<-35||F>-10&&F<60||F>90);for(const[F,Y]of[[4.2,0],[-5.2,1]]){let H=0;for(let k=S;k<132;k+=x,H++)H%11===10||L(k)||n.box(R,F,k,.5,1.3,.9,"TRANS_ORANGE",c(Math.floor(H/11)+Y))}for(const F of M)L(F)||n.box(R+N*.2,-8,F,1.2,1.6,16,"DARK_BLUISH_GRAY");for(let F=0;F<M.length;F++){const H=((F===0?S-2:M[F-1])+M[F])/2;L(H)||(n.box(R+N*.15,5.8,H+(F%2===0?-3:3),.8,12+F%3*3,1.6,"DARK_BLUISH_GRAY"),n.box(R+N*.2,-7.7,H-7,.9,3.2,1.6,"GUNMETAL"),n.box(R+N*.2,-7.7,H+4+F%2*3,.9,5,1.2,"GUNMETAL"))}}{const N=d[8];n.poly(C,p,0,[[-7.2,-84],[7.2,-84],[.5,-126],[-.5,-126]],.8,"DARK_RED"),n.box(C,p,26,14.4,220,.8,"DARK_RED"),n.poly(C,p+.8,0,[[-6,-84],[6,-84],[.5,-128],[-.5,-128]],2.7,"BLACK");let R=-84;for(;R<136;){const L=Math.min(22,136-R);n.box(C,p+.8,R+L/2+.1,12,L-.2,2.7,"BLACK"),R+=L}n.mast(C,p+4.5,-116,6,.3,"GUNMETAL"),n.mast(C-1.4,p+4.5,-112,3.5,.35,"GUNMETAL");for(const L of[-104,-76,126])n.studded(C,p+3.5,L,7.5,L<-90?7.5:10,1,"DARK_BLUISH_GRAY");for(const L of[-1,1]){let F=N.sh+1;for(;F<xn-1;){const Y=Math.min(14,xn-F);n.box(C+L*(N.hw-.6),p,F+Y/2,1.2,Y-.25,.6,"LIGHT_BLUISH_GRAY"),F+=Y}for(const Y of[-64,-36,112,130])n.grille(C+L*8.6,p,Y,2.2,6,"DARK_BLUISH_GRAY");for(const[Y,H]of[[-92,5],[-80,3],[-50,4]])n.box(C+L*7.9,p,Y,1.6,H,1.4,"GUNMETAL");n.box(C+L*6.4,p+3.5,-96,.8,18,.6,"DARK_RED")}}{const N=[[-10.4,104],[10.4,104],[10.4,-16],[0,-32],[-10.4,-16]],R=[[-7.6,94],[7.6,94],[7.6,-2],[0,-14],[-7.6,-2]],L=[[-4.6,82],[4.6,82],[4.6,8],[0,0],[-4.6,8]];n.poly(C,p,0,N,_,"BLACK"),n.poly(C,p+_,0,R,m,"DARK_BLUISH_GRAY"),n.poly(C,p+_+m,0,L,g,"BLACK");for(const F of[-1,1]){n.poly(C,p+_,0,vn([F*10.4,-16],[0,-32],1.3,[0,0]),.6,"LIGHT_BLUISH_GRAY"),n.poly(C,p+_+m,0,vn([F*7.6,-2],[0,-14],1.2,[0,20]),.5,"LIGHT_BLUISH_GRAY"),n.box(C+F*10.55,p+1.2,44,.5,116,1.2,"DARK_RED");let Y=0;for(let H=-12;H<102;H+=2.6,Y++)Y%9!==8&&(n.box(C+F*10.45,p+3.8,H,.5,1.3,.9,"TRANS_ORANGE",c(Math.floor(Y/9)+2)),n.box(C+F*10.45,p+6.6,H,.5,1.3,.9,"TRANS_ORANGE",c(Math.floor(Y/9)+1)))}u(C,10.4,-16,-32,p+3.8,.15,0),u(C,10.4,-16,-32,p+6.6,.15,1);for(const F of[-1,1]){for(let Y=-14;Y<102;Y+=15)n.box(C+F*9.75,p+_,Y+7,1.3,14.6,.6,"LIGHT_BLUISH_GRAY");for(const Y of[10,40,66])n.studded(C+F*6.1,p+_+m,Y,2.5,10,1,"DARK_BLUISH_GRAY");n.box(C+F*8.9,p+_,30,1.4,4,1.6,"GUNMETAL"),n.box(C+F*8.9,p+_,58,1.4,6,1.2,"GUNMETAL")}n.studded(C,p+_+m,88,10,10,1,"DARK_BLUISH_GRAY"),n.mast(C-3,p+_+m+g,72,9,.35,"GUNMETAL"),n.mast(C+1.5,p+_+m+g,76,14,.3,"GUNMETAL"),n.mast(C+3.2,p+_+m+g,70,6,.4,"GUNMETAL")}for(const N of[-20,55]){const R=C+v*22.5;n.poly(R,-7,N,[[0,-10],[v*9.5,-7],[v*13,0],[v*9.5,7.5],[0,10]],13,"BLACK"),n.poly(R,6,N,[[0,-7.5],[v*8.5,-5.5],[v*11.5,0],[v*8.5,6],[0,8]],1,"DARK_BLUISH_GRAY"),n.poly(R,-8.2,N,[[0,-8],[v*8,-5.5],[v*10.5,0],[v*8,6],[0,8]],1.2,"DARK_BLUISH_GRAY"),n.poly(R,-1.5,N,vn([v*9.5,-7],[v*13,0],-.6,[0,0]),2,"DARK_RED"),n.poly(R,-1.5,N,vn([v*13,0],[v*9.5,7.5],-.6,[0,0]),2,"DARK_RED")}n.box(C,-18,xn+.6,38,1.2,30,"DARK_BLUISH_GRAY"),n.box(C,12.2,xn+1.3,38,.6,.8,"LIGHT_BLUISH_GRAY"),n.box(C,-1,xn+1.3,41,.5,2.5,"DARK_RED");for(const N of[-5.5,5.5])n.grille(C+N,17.5,xn-.4,6,2.4,"DARK_BLUISH_GRAY",{rot:[Math.PI*.5,0,0]});for(const N of[-10,10])n.nozzle(C+N,-1,xn-6,8.2,7.6,15,{outer:"DARK_BLUISH_GRAY",core:s,coreKey:"dn_engine",segments:16});for(const N of[-11,0,11])n.nozzle(C+N,12,xn-3,3.2,2.9,9,{outer:"DARK_BLUISH_GRAY",core:s,coreKey:"dn_engine",segments:10,ribs:1});for(const N of[-6.5,6.5])n.nozzle(C+N,-15,xn-3,3,2.7,8,{outer:"DARK_BLUISH_GRAY",core:s,coreKey:"dn_engine",segments:10,ribs:1})}{const v=[[-31.5,-37],[31.5,-37],[31.5,-52],[0,-63],[-31.5,-52]];n.poly(0,-12,0,[[-26,-39],[26,-39],[26,-50],[0,-59],[-26,-50]],2.5,"DARK_BLUISH_GRAY"),n.poly(0,-9.5,0,v,15.5,"BLACK"),n.poly(0,6,0,[[-27,-39],[27,-39],[27,-51],[0,-60.5],[-27,-51]],4,"DARK_BLUISH_GRAY"),n.poly(0,10,0,[[-20,-41],[20,-41],[20,-50],[0,-57],[-20,-50]],1.5,"BLACK");for(const C of[-1,1])n.poly(0,6,0,vn([C*31.5,-52],[0,-63],1.4,[0,-45]),.6,"LIGHT_BLUISH_GRAY");u(0,31.5,-52,-63,2.5,.07,1),u(0,31.5,-52,-63,-1.5,.07,2)}{n.poly(0,-17,0,[[-26,54],[26,54],[26,-2],[0,-16],[-26,-2]],7,"DARK_BLUISH_GRAY"),n.poly(0,-10,0,[[-31.5,58],[31.5,58],[31.5,-6],[0,-24],[-31.5,-6]],26,"BLACK"),n.poly(0,16,0,[[-42,56],[42,56],[42,-1],[0,-19],[-42,-1]],6,"BLACK"),n.poly(0,22,0,[[-30,52],[30,52],[30,4],[0,-10],[-30,4]],5,"DARK_BLUISH_GRAY"),n.poly(0,27,0,[[-20,48],[20,48],[20,12],[0,2],[-20,12]],4,"BLACK");for(const v of[-1,1])n.poly(0,16,0,vn([v*31.5,-6],[0,-24],1.4,[0,20]),.6,"LIGHT_BLUISH_GRAY"),n.poly(0,22,0,vn([v*42,-1],[0,-19],1.4,[0,20]),.6,"LIGHT_BLUISH_GRAY"),n.poly(0,27,0,vn([v*30,4],[0,-10],1.4,[0,20]),.6,"LIGHT_BLUISH_GRAY"),n.poly(0,31,0,vn([v*20,12],[0,2],1.2,[0,20]),.5,"LIGHT_BLUISH_GRAY"),n.mast(v*16,31,44.5,10,.35,"GUNMETAL"),n.mast(v*18,31,46.5,6,.4,"GUNMETAL"),n.mast(v*13.5,31,46.5,14,.3,"GUNMETAL"),n.poly(v*13,31,35,Yi(2.6,7,5),9,"BLACK"),n.poly(v*13,40,34.6,Yi(1.9,5.6,4),3,"DARK_BLUISH_GRAY"),n.cyl(v*13,43,34.8,1.6,0,6,"BLACK",{segments:5}),n.grille(v*24,27,30,4,10,"DARK_BLUISH_GRAY"),n.poly(0,3.6,0,vn([v*31.5,-6],[0,-24],-.8,[0,20]),1.4,"DARK_RED");u(0,31.5,-6,-24,7,.065,2),u(0,31.5,-6,-24,.5,.065,0),u(0,42,-1,-19,18.5,.06,1)}{n.poly(0,-16,0,[[-31.5,141],[31.5,141],[31.5,98],[0,90],[-31.5,98]],32,"BLACK"),n.box(0,-20,118,52,40,4,"DARK_BLUISH_GRAY"),n.poly(0,16,0,[[-44,139],[44,139],[44,100],[0,94],[-44,100]],5,"BLACK"),n.box(0,21,120,46,30,3,"DARK_BLUISH_GRAY");for(const v of[-1,1])n.poly(0,21,0,vn([v*44,100],[0,94],1.4,[0,120]),.6,"LIGHT_BLUISH_GRAY"),n.grille(v*12,24,125,10,12,"DARK_BLUISH_GRAY"),n.mast(v*20,24,128,7,.4,"GUNMETAL");n.box(0,-12,xn+.8,44,1.2,24,"GUNMETAL");for(const v of[-8,-2,4])n.box(0,v,xn+1.4,34,.8,2.2,"TRANS_ORANGE",{materialOverride:s,materialKey:"dn_engine",isEngine:!0}),n.box(0,v+2.4,xn+1.8,36,1.2,1.4,"DARK_BLUISH_GRAY")}{n.barZ(0,-2,-112,-8,6,"GUNMETAL",{segments:8});for(let C=-104,G=0;C<-64;C+=8,G++)n.barZ(0,-2,C,C+2.4,7.3,G%2===0?"BLACK":"DARK_RED",{segments:8});n.barZ(0,-2,-65.5,-61.5,8.4,"DARK_BLUISH_GRAY",{segments:8}),n.barZ(0,-2,-38,-34,8.4,"DARK_BLUISH_GRAY",{segments:8}),n.barZ(0,-2,-27,-22,8.8,"DARK_BLUISH_GRAY",{segments:8});{const N=17.6*Math.tan(Math.PI/8);for(let L=0;L<8;L++){const F=L/8*Math.PI*2+Math.PI/8;n.box(Math.cos(F)*4.6,-2+Math.sin(F)*4.6,-118,N,13,8.8-4.6,"DARK_BLUISH_GRAY",{rot:[0,0,F-Math.PI/2]}),n.box(Math.cos(F)*5.6,-2+Math.sin(F)*5.6,-124.6,1.1,.5,2.3,"BLACK",{rot:[0,0,F-Math.PI/2]})}const R=2*9.7*Math.tan(Math.PI/8);for(let L=0;L<8;L++){const F=L/8*Math.PI*2+Math.PI/8;n.box(Math.cos(F)*8.6,-2+Math.sin(F)*8.6,-121,R,2.2,1.1,"DARK_RED",{rot:[0,0,F-Math.PI/2]}),n.box(Math.cos(F)*8.6,-2+Math.sin(F)*8.6,-115.5,2.2,4.5,.5,"TRANS_ORANGE",{...l,rot:[0,0,F-Math.PI/2]})}n.barZ(0,-2,-111.5,-109,9.4,"DARK_RED",{segments:8}),n.barZ(0,-2,-120,-111.5,4.7,"BLACK",{segments:8}),n.cylZ(0,-2,-120,4.5,4.5,.6,-1,"TRANS_ORANGE",{...l,segments:16}),n.cylZ(0,-2,-120.6,2.9,2.9,.5,-1,"GUNMETAL",{segments:8}),n.cylZ(0,-2,-121.1,2,.5,2.2,-1,"TRANS_ORANGE",{...l,segments:8})}n.barZ(0,-2,56,94,8,"BLACK",{segments:8});for(let C=61;C<90;C+=7)n.barZ(0,-2,C,C+1.6,8.7,"TRANS_ORANGE",{...l,segments:8}),n.barZ(0,-2,C+1.6,C+3.4,9.2,"GUNMETAL",{segments:8})}const I=e.checkConnectivity();I.connected||console.warn(`[dreadnought] hull has ${I.detachedCount} detached parts in ${I.componentCount} components`);const P=e.build(`Dreadnought_${i}`),U=P.group,w=[],T=[];{const v=le("TRANS_ORANGE",{emissive:1.9,unique:!0});r.push(v);const C=new ue({studScale:Wt,detail:"hero",seed:4410,studSegments:6}),G=20,N=new Xa(C,-G),R=[{y:0,h:2.5,hex:Yi(10,18,15),dz:0,c:"BLACK",edge:!0},{y:2.5,h:10,hex:Yi(7,15.5,12.5),dz:0,c:"DARK_BLUISH_GRAY",edge:!0},{y:12.5,h:9,hex:Yi(5.8,15,10.5),dz:-.9,c:"BLACK",edge:!0},{y:21.5,h:8,hex:Yi(4.8,14.4,8.8),dz:-1.8,c:"DARK_BLUISH_GRAY",edge:!0},{y:29.5,h:1.5,hex:Yi(4,13.2,7.8),dz:-2.2,c:"BLACK",edge:!1},{y:31,h:3.5,hex:Yi(5.2,15.2,9),dz:-2.4,c:"BLACK",edge:!0},{y:34.5,h:1.2,hex:Yi(3.8,11.5,6.8),dz:-2.4,c:"DARK_BLUISH_GRAY",edge:!1}];for(const H of R)N.poly(0,H.y,H.dz,H.hex,H.h,H.c),H.edge&&(N.poly(0,H.y+H.h,H.dz,vn(H.hex[5],H.hex[0],.9,[0,0]),.5,"LIGHT_BLUISH_GRAY"),N.poly(0,H.y+H.h,H.dz,vn(H.hex[0],H.hex[1],.9,[0,0]),.5,"LIGHT_BLUISH_GRAY"));const L=Yi(4.7,14.1,8.3);for(const[H,k]of[[L[5],L[0]],[L[0],L[1]]])N.poly(0,29.65,-2.2,vn(H,k,.9,[0,0]),1.2,"TRANS_ORANGE",{materialOverride:v,materialKey:"dn_slit"});N.profile(0,2.5,0,[[0,-15.9],[27,-16.8],[27,-15.9],[0,-15]],1,"LIGHT_BLUISH_GRAY"),N.cyl(0,35.7,0,2.6,0,9,"BLACK",{segments:6}),N.mast(-2,35.7,3.4,7,.3,"GUNMETAL"),N.mast(2.1,35.7,4,9,.25,"GUNMETAL"),N.mast(0,35.7,5.2,4.5,.4,"GUNMETAL"),N.barX(-3.2,3.2,41,4,.22,"GUNMETAL");const F=new D(0,31+Ka+G,30),Y=Pl(C,{id:`${i}_bridge`,name:`${t} Command Tower`,kind:"bridge",parentId:i,localPos:F,radius:22,hp:900,beaconMaterial:v});U.add(Y.mesh),w.push(Y)}for(const[v,C]of[-1,1].entries()){const G=le("TRANS_RED",{emissive:1.25,unique:!0});r.push(G);const N=new ue({studScale:Wt,detail:"hero",seed:4420+v,studSegments:6}),R=new Xa(N,0),L={materialOverride:G,materialKey:"dn_crystal"};R.poly(0,0,0,Go(8.6),2.6,"BLACK"),R.poly(0,2.6,0,Go(7),1.4,"DARK_BLUISH_GRAY"),R.poly(0,4,0,Go(4.6),1,"BLACK");for(const[H,k]of Go(7.6))R.cyl(H,2.6,k,.8,.12,4.2,"DARK_BLUISH_GRAY",{segments:4});for(const[H,k]of Go(5.6))R.box(H,4,k,.9,.9,.8,"TRANS_RED",L);R.cyl(0,5,0,1.9,1.9,4.2,"TRANS_RED",{...L,segments:6}),R.cyl(0,9.2,0,1.9,0,2.6,"TRANS_RED",{...L,segments:6});for(let H=0;H<3;H++){const k=H/3*Math.PI*2+.5,z=Math.sin(k),q=-Math.cos(k),J=[q*.38,0,-z*.38];R.cyl(z*1.9,4.6,q*1.9,1.05,1.05,2.6,"TRANS_RED",{...L,segments:6,rot:J}),R.cyl(z*(1.9+2.6*.37),4.6+2.6*.93,q*(1.9+2.6*.37),1.05,0,1.5,"TRANS_ORANGE",{...L,segments:6,rot:J})}const F=new D(C*Ki,36+Ka,20),Y=Pl(N,{id:`${i}_shield_${v===0?"port":"stbd"}`,name:`${t} ${v===0?"Port":"Starboard"} Shield Array`,kind:"shield_dome",parentId:i,localPos:F,radius:12,hp:550,beaconMaterial:G});U.add(Y.mesh),w.push(Y)}[[-13,11.5,-48],[13,11.5,-48],[-Ki,26.5,-52],[Ki,26.5,-52],[-Ki,26.5,118],[Ki,26.5,118],[-Ki-31.5,7,-20],[Ki+31.5,7,-20],[-Ki-31.5,7,55],[Ki+31.5,7,55],[-15,24,108],[15,24,108]].forEach(([v,C,G],N)=>{const R=new ue({studScale:Wt,detail:"hero",seed:4430+N,studSegments:6}),L=new Xa(R,0);L.poly(0,0,0,Go(5.2),1.6,"GUNMETAL"),L.taper(0,1.6,.6,8.6,4.8,4.2,2.2,10.5,"DARK_BLUISH_GRAY"),L.box(0,1.6,5.6,7.2,1.8,3.6,"GUNMETAL");for(const k of[-1.5,1.5])L.barZ(k,3.3,-16,-2,.6,"GUNMETAL",{segments:8}),L.barZ(k,3.3,-6.5,-3,.95,"DARK_BLUISH_GRAY",{segments:8});L.mast(-2.6,5.4,3.5,3.5,.25,"GUNMETAL");const F=new D(v,C+Ka,G),Y=new D(0,3.3,-16),H=Pl(R,{id:`${i}_turret_${N}`,name:`${t} Battery #${N+1}`,kind:"turret",parentId:i,localPos:F,radius:9,hp:340,muzzleOffset:Y});U.add(H.mesh),w.push(H),T.push(F.clone().add(Y))}),U.updateMatrixWorld(!0);const b=new cn().setFromObject(U),E=new D(Math.max(Math.abs(b.min.x),Math.abs(b.max.x)),Math.max(Math.abs(b.min.y),Math.abs(b.max.y)),Math.max(Math.abs(b.min.z),Math.abs(b.max.z))),y=E.length();return{id:i,name:t,type:"dreadnought",faction:"dark",root:U,subsystems:w,turretMuzzles:T,engineMeshes:P.engineMeshes,halfExtents:E,boundingRadius:y,hp:4200,maxHp:4200,shields:1800,maxShields:1800,destroyed:!1,brickColors:P.brickColors,updateAnimation:(v,C)=>{s.emissiveIntensity=2.6+Math.sin(C*3.1)*.22;for(let N=0;N<a.length;N++)a[N].emissiveIntensity=1.35+Math.sin(C*1.7+N*2.09)*.16+Math.sin(C*6.3+N*1.3)*.05;const G=.5+.5*Math.sin(C*2.2);o.emissiveIntensity=1.25+G*G*1.1;for(const N of w)if(!N.destroyed&&N.beaconMaterial){const R=N.kind==="bridge"?1.9:1.25;N.beaconMaterial.emissiveIntensity=R*(1+Math.sin(C*2.6+N.localPosition.x*.05)*.16)}},dispose:()=>{U.traverse(v=>{v instanceof ve&&v.geometry.dispose()});for(const v of r)v.dispose()}}}const Ft=1.5,Te=_e*Ft,Jo=Math.PI/2,m2=Math.PI*2;let Il=class{constructor(t){this.asm=t}box(t,e,n,s,o,a,r){this.asm.addBrick(t/Ft,e/Te,n/Ft,s/Ft,o/Ft,a/Te,r)}tile(t,e,n,s,o,a,r){this.asm.addBrick(t/Ft,e/Te,n/Ft,s/Ft,o/Ft,a/Te,{...r,studs:!1})}panel(t,e,n,s,o,a,r){this.asm.addTiledPanel(t/Ft,e/Te,n/Ft,s/Ft,o/Ft,a/Te,r)}slope(t,e,n,s,o,a,r){this.asm.addSlope(t/Ft,e/Te,n/Ft,s/Ft,o/Ft,a/Te,{matte:!1,studs:!1,...r})}curve(t,e,n,s,o,a,r){this.asm.addCurvedSlope(t/Ft,e/Te,n/Ft,s/Ft,o/Ft,a/Te,r)}wedge(t,e,n,s,o,a,r,c,l){this.asm.addTaperedWedge(t/Ft,e/Te,n/Ft,s/Ft,o/Ft,a/Te,r/Te,c/Ft,{...l,yFrontOffsetPlates:(l.yFront??0)/Te})}cyl(t,e,n,s,o,a,r){this.asm.addCylinder(t/Ft,e/Te,n/Ft,s/Ft,o/Ft,a/Te,{studs:!1,...r})}cylZ(t,e,n,s,o,a,r){this.cyl(t,e,n,o,a,s,{...r,rot:[-Jo,0,0]})}dome(t,e,n,s,o,a){this.asm.addDome(t/Ft,e/Te,n/Ft,s/Ft,o/Ft,a)}dish(t,e,n,s,o,a){this.asm.addDish(t/Ft,e/Te,n/Ft,s/Ft,o/Ft,a)}bar(t,e,n,s,o,a){this.asm.addBar(t/Ft,e/Te,n/Ft,s/Ft,o/Ft,a)}poly(t,e,n,s,o,a){this.asm.addPolygonPlate(t/Ft,e/Te,n/Ft,s.map(([r,c])=>[r/Ft,c/Ft]),o/Te,a)}nozzle(t,e,n,s,o,a,r){this.asm.addEngineNozzle(t/Ft,e/Te,n/Ft,s/Ft,o/Ft,a/Te,r)}grille(t,e,n,s,o,a){this.asm.addGrille(t/Ft,e/Te,n/Ft,s/Ft,o/Ft,a)}stud(t,e,n,s){this.asm.addSingleStud(t/Ft,e/Te,n/Ft,s)}radial(t,e,n,s,o,a,r){const c=Math.cos(t)*e,l=Math.sin(t)*e;this.asm.addBrick(c/Ft,l/Te,s/Ft,o/Ft,a/Ft,(n-e)/Te,{studs:!1,...r,rot:[0,0,t-Jo]})}};function Dl(i,t){const e=i.build(`Sub_${t.id}`);return e.group.position.copy(t.localPos),{id:t.id,name:t.name,kind:t.kind,faction:"light",parentId:t.parentId,mesh:e.group,localPosition:t.localPos.clone(),worldPosition:t.localPos.clone(),radius:t.radius,hp:t.hp,maxHp:t.hp,destroyed:!1,brickColors:e.brickColors,muzzleOffset:t.muzzleOffset?.clone(),beaconMaterial:t.beaconMaterial}}const De={color:"WHITE"},Ze={color:"LIGHT_BLUISH_GRAY"},Oo={color:"DARK_BLUISH_GRAY"},sn={color:"DARK_TURQUOISE"},Ps={color:"BRIGHT_LIGHT_ORANGE"},Ul={color:"GUNMETAL"},Nn=14,ts=13,Ur=3.5,mn=-3,Bl=-74,gi=-44,_i=60,Xi=32,Is=8,xc=9,Nl=2.2,Kn=-3,g2=-22,Br=-6,Ds=56,Ue=mn+ts/2,Nr=Kn+xc/2;function _2(i,t){const e=new ue({studScale:Ft,detail:"hero",seed:5501,studSegments:6}),n=new Il(e),s=[],o=le("TRANS_LIGHT_BLUE",{emissive:1.6,unique:!0}),a=le("TRANS_LIGHT_BLUE",{emissive:2.9,unique:!0}),r=le("TRANS_LIGHT_BLUE",{emissive:2.6,unique:!0});r.emissive.set("#9FF4FF"),s.push(o,a,r);const c={color:"TRANS_LIGHT_BLUE",materialOverride:o,materialKey:"aur_frg_glow",studs:!1},l={color:"TRANS_LIGHT_BLUE",materialOverride:r,materialKey:"aur_frg_blink",studs:!1},u=(w,T,A,b,E,y,v,C,G,N=Ze)=>{const R=b-A,L=(A+b)/2,F=T-y/2+v,Y=T+y/2-v;n.box(w,F,L,E,R,Y-F,{...G,studs:!1}),n.box(w,Y,L,E-2*v,R,v,{...C,studs:!1}),n.box(w,T-y/2,L,E-2*v,R,v,{...N,studs:!1});for(const H of[-1,1]){const k=[0,-H*Jo,0];n.slope(w+H*(E/2-v/2),Y,L,R,v,v,{...C,rot:k,crestStuds:.02}),n.slope(w+H*(E/2-v/2),F-v,L,R,v,v,{...N,rot:k,crestStuds:.02,inverted:!0})}},d=(w,T,A,b,E,y,v,C)=>{const G=A-b,N=(A+b)/2,R=y/2,L=Math.max(.5,y*.07);n.wedge(w,T,N,E,E*.09,R,L,G,{...v,yFront:-L*.4}),n.wedge(w,T-R,N,E,E*.09,R,L,G,{...C,yFront:R-L*.6})};for(let w=gi;w<_i-.01;w+=8){const T=Math.min(_i,w+8),A=Math.round((w-gi)/8)%4===3;u(0,mn,w,T,Nn,ts,Ur,De,A?sn:Ze)}d(0,mn,gi+.5,Bl,Nn,ts,De,Ze),u(0,mn,gi-1,gi+1.4,Nn+1,ts+1,Ur+.3,sn,sn,sn);for(const w of[-1,1])n.wedge(w*3.4,Ue-.2,gi-8,3.2,1.2,.6,.4,10,{...Ps,yFront:-1.8});n.wedge(0,mn-.9,Bl+3,2.6,.6,1.6,.6,6,{...Ps,yFront:.4});{const w=gi+.5-Bl,T=Math.max(.5,ts*.07),A=ts/2-(T-T*.4),b=26;n.wedge(0,Ue-.1,gi+.5-b/2,3,.7,.9,.5,b,{...Ze,yFront:-(A*b)/w}),n.wedge(0,Ue+.7,gi-6.5,1.2,.4,.3,.2,13,{...sn,yFront:-(A*13)/w});for(const E of[-1,1])for(const y of[-48,-51.5,-55]){const v=(gi+.5-y)/w,C=Nn/2*(1-v*.91);n.box(E*(C-.05),mn+.6,y,.3,2.2,.7,{...c,rot:[0,E*Math.atan2(Nn*.455,w),0]})}}n.panel(0,Ue,8,Nn-2*Ur-.6,96,.6,{...De,tileW:2,tileD:3,studRatio:.28,accentColor:"LIGHT_BLUISH_GRAY",accentRatio:.25}),n.tile(0,Ue+.6,-14,1.4,34,.3,sn),n.tile(0,Ue+.6,46,1.4,20,.3,sn);for(const w of[-1,1]){for(let T=gi+3;T<_i-6;T+=4)n.tile(w*(Nn/2+.15),mn+1,T+2,.3,2.4,.8,c);n.tile(w*(Nn/2+.15),mn-1.2,6,.3,96,1,sn),n.tile(w*(Nn/2+.15),mn-1.2,-34,.3,8,1,Ps);for(const T of[-6,22,44])n.grille(w*(Nn/2-Ur/2-.2),Ue-1.3,T,1.6,5,Oo)}for(let w=gi+4;w<_i-4;w+=6)n.box(0,mn-ts/2-.9,w+3,3.4,5.4,.9,{...Oo,studs:!1});n.dome(0,mn-ts/2-.9,14,2.6,1.8,{...De,rot:[Math.PI,0,0],segments:14,rings:4});for(const w of[-1,1]){const T=w*Xi;for(let rt=Br;rt<Ds-.01;rt+=8){const ft=Math.min(Ds,rt+8),vt=Math.round((rt-Br)/8)%4===1;u(T,Kn,rt,ft,Is,xc,Nl,De,vt?sn:Ze)}d(T,Kn,Br+.4,g2,Is,xc,De,Ze),n.wedge(T,Nr-.3,Br-4,2.4,.8,.5,.3,6,{...Ps,yFront:-1.8}),n.tile(T,Nr,26,Is-2*Nl-.4,56,.4,De),n.tile(T,Nr+.4,26,1,50,.25,sn);for(let rt=Br+2;rt<Ds-6;rt+=4)n.tile(T+w*(Is/2+.15),Kn+.6,rt+2,.3,2,.7,c);n.tile(T+w*(Is/2+.15),Kn-1.4,26,.3,58,.9,sn);const A=w*(Nn/2-.5),b=w*(Xi-Is/2+.5),E=-2,y=15,v=21,C=16,G=Kn-1.4,N=2.8;n.poly(0,G,0,[[A,E],[b,E+y],[b,E+y+C],[A,E+v]],N,De);const R=b-A,L=Math.hypot(R,y),F=Math.atan2(R,y),Y=-w*y/L,H=w*R/L,k=(rt,ft)=>[A+R*rt+Y*ft,E+y*rt+H*ft],z=G+N,q=(rt,ft,vt,dt)=>{const[lt,gt]=k(.5,rt);n.box(lt,z,gt,ft,L-3,vt,{...dt,studs:!1,rot:[0,F,0]})};q(1.2,1.6,.3,sn),q(4.6,4,.5,Ze),q(9.6,4.6,.3,De);for(const rt of[.22,.44,.66]){const[ft,vt]=k(rt,12.6);n.stud(ft,z,vt,{...c,radius:.34})}{const[rt,ft]=k(.5,6.5);n.box(rt,G-.8,ft,3,L-4,.8,{...Oo,studs:!1,rot:[0,F,0]})}n.box(w*(Nn/2+3),-6.4,14,6,10,1.8,{...Oo,studs:!1});const J=w*(Xi+Is/2-.4),j=w*40;n.poly(0,Kn-.6,0,[[J,38],[j,48],[j,54],[J,55]],1.2,De),n.tile(w*39.2,Kn+.6,51,1.4,5.6,.25,sn),n.tile((J+j)/2,Kn+.6,53.6,3.6,1.4,.25,Ps)}{const v=N=>4+13*N/20,C=N=>27+-4.5*N/20;n.poly(1.8/2,Ue,0,[[0,4],[20,17],[20,22.5],[0,27]],1.8,{...De,rot:[0,0,Jo]}),n.box(0,Ue,31/2+1,4.2,25,1.4,{...Ze,studs:!1}),n.slope(0,Ue,4-1.5,4.2,3,1.4,{...Ze,crestStuds:.2});const G=(N,R,L,F=.6)=>{const Y=v(N+R)+F,H=C(N+R)-F;for(const k of[-1,1])n.box(k*(1.8/2+.12),Ue+N,(Y+H)/2,.24,H-Y,R,{...L,studs:!1})};G(6.2,1.4,sn),G(12.6,.7,Ps,1),G(1.6,2.2,Oo,2.4);for(const N of[.22,.42,.62,.82]){const R=20*N;n.box(0,Ue+R-.3,v(R)+.4,1.8+.36,.9,.6,l)}n.box(0,Ue+20,18,1.8+.36,1.8,.5,l),n.box(0,Ue+20,22.5-.9,1.8+.36,1.6,.5,l),n.tile(0,Ue+20,(17+22.5)/2,1.8,22.5-17-3.6,.5,Ze),n.bar(-.3,Ue+20+.5+.6,17+2.6,1.2,.2,{...Ze,axis:"y"}),n.bar(.3,Ue+20+.5+.4,22.5-2.6,.8,.2,{...Ze,axis:"y"}),n.stud(-.3,Ue+20+1.7,17+2.6,{...l,radius:.36}),n.dish(0,Ue+20+.5,(17+22.5)/2,1.3,.4,{...De,rot:[.5,0,0],segments:12})}u(0,mn,_i-6,_i,Nn+1.2,ts+1.2,Ur+.3,De,De,Ze),n.tile(Nn/2+.75,mn-.8,_i-3,.3,4.6,1.6,sn),n.tile(-Nn/2-.75,mn-.8,_i-3,.3,4.6,1.6,sn);const f={outerColor:"WHITE",coreColor:"TRANS_LIGHT_BLUE",coreMaterialOverride:a,coreMaterialKey:"aur_frg_engine",ribs:2,segments:16};n.cylZ(0,mn,_i+1.2,1.4,5.8,5.8,{...Ze,segments:16}),n.cylZ(0,mn,_i+.1,.6,6.2,6.2,{...sn,segments:16}),n.nozzle(0,mn,_i+.6,4.2,5,74-_i-.6,f);for(const w of[-1,1])u(w*Xi,Kn,Ds-5,Ds,Is+1,xc+1,Nl+.3,De,De,Ze),n.cylZ(w*Xi,Kn,Ds+1,1.2,4,4,{...Ze,segments:14}),n.cylZ(w*Xi,Kn,Ds+.1,.5,4.4,4.4,{...sn,segments:14}),n.nozzle(w*Xi,Kn,Ds+.5,2.9,3.5,10,f);const h=e.build("AuroraFrigate"),p=h.group,_=[],m=[],g=[],S=(w,T)=>{p.add(T.mesh),_.push(T),T.mesh.updateMatrix(),g.push(...w.getPartBoxes(T.mesh.matrix))};{const w=le("TRANS_LIGHT_BLUE",{emissive:1.9,unique:!0});s.push(w);const T={color:"TRANS_LIGHT_BLUE",materialOverride:w,materialKey:"aur_frg_bridge",studs:!1},A=new ue({studScale:Ft,detail:"hero",seed:5510,studSegments:6}),b=new Il(A);b.box(0,0,0,7.4,15,.9,{...Ze,studs:!1}),b.box(0,.9,1.5,6.6,9,2.6,{...De,studs:!1}),b.curve(0,.9,-4.6,6.6,3.4,2.6,{...De,segments:5}),b.slope(0,.9,7.2,6.6,3,2.6,{...Ze,rot:[0,Math.PI,0],crestStuds:.2}),b.tile(0,2,-5.6,5.2,.4,.9,T);for(const y of[-1,1])b.tile(y*3.4,2,.4,.3,7,.9,T),b.tile(y*3.4,1.2,.4,.3,7,.4,sn);b.dome(0,3.5,1.2,2.6,1.7,{...De,segments:16,rings:4}),b.cyl(0,3.5+1.6,1.2,.9,.7,.4,{...T,segments:10}),b.tile(0,3.5,4.6,4.8,1,.3,Ps),b.bar(1.6,3.5+2.2,4.4,4.4,.18,{...Ze,axis:"y"});const E=Dl(A,{id:`${i}_bridge`,name:`${t} Command Blister`,kind:"bridge",parentId:i,localPos:new D(0,Ue,-26),radius:9,hp:460,beaconMaterial:w});S(A,E)}[-1,1].forEach((w,T)=>{const A=le("MEDIUM_AZURE",{emissive:1.8,unique:!0});A.color.set("#1FB5A4"),A.emissive.set("#20E8C4"),s.push(A);const b={color:"MEDIUM_AZURE",materialOverride:A,materialKey:`aur_frg_teal_${T}`,studs:!1},E=7.6,y=new ue({studScale:Ft,detail:"hero",seed:5520+T,studSegments:6}),v=16,C=R=>2*R*Math.sin(Math.PI/v)+.25,G=(R,L,F,Y,H,k,z)=>{y.addBrick(Math.cos(R)*L/Ft,(Math.sin(R)*L-E)/Te,k/Ft,Y/Ft,H/Ft,(F-L)/Te,{studs:!1,...z,rot:[0,0,R-Jo]})};for(let R=0;R<v;R++){const L=R/v*m2+Math.PI/v;G(L,4.4,5.6,C(5.6),4.6,0,Oo),G(L,5.6,7,C(7),2.2,0,b);for(const F of[-1.75,1.75])G(L,5.4,7.6,C(7.6),1.3,F,R%4===1&&F<0?Ps:De)}for(const R of[Jo,w>0?0:Math.PI])G(R,7.2,8.8,1.4,1.4,0,Ze),G(R,8.8,9.6,1,1,0,b);const N=Dl(y,{id:`${i}_shield_${T}`,name:`${t} Shield Emitter #${T+1}`,kind:"shield_dome",parentId:i,localPos:new D(w*Xi,Kn+E,6),radius:9,hp:300,beaconMaterial:A});S(y,N)}),[[0,Ue,-38,!1],[0,mn-ts/2,-34,!0],[-Xi,Nr,40,!1],[Xi,Nr,40,!1],[-4.2,Ue,44,!1],[4.2,Ue,44,!1]].forEach(([w,T,A,b],E)=>{const y=new ue({studScale:Ft,detail:"hero",seed:5530+E,studSegments:6}),v=new Il(y);v.cyl(0,0,0,2.3,2.1,.9,{...De,segments:12}),v.cyl(0,.75,0,2.35,2.35,.3,{...Ul,segments:12}),v.dome(0,1.05,.3,1.9,1.7,{...De,segments:12,rings:4}),v.box(0,1.2,-1.1,2.4,1.6,1.2,{...De,studs:!1}),v.bar(-.6,1.7,-3.2,4.6,.26,{...Ul,axis:"z"}),v.bar(.6,1.7,-3.2,4.6,.26,{...Ul,axis:"z"});const C=new D(w,T,A),G=new D(0,b?-1.7:1.7,-5.6),N=Dl(y,{id:`${i}_turret_${E}`,name:`${t} Laser Battery #${E+1}`,kind:"turret",parentId:i,localPos:C,radius:5,hp:220,muzzleOffset:G});b&&(N.mesh.rotation.z=Math.PI),S(y,N),m.push(C.clone().add(G))});const M=[...e.getPartBoxes(),...g],I=wi(M,.3*Ft);p.userData.brickPartCount=I.totalParts,p.userData.brickConnectivity=I,I.connected||console.warn(`[aurora-frigate] ${I.detachedCount} detached part(s) across ${I.componentCount} components`,I.detachedBoxes.slice(0,6).map(w=>w.getCenter(new D).toArray().map(T=>T.toFixed(1)).join(","))),p.updateMatrixWorld(!0);const P=new cn().setFromObject(p),U=new D(Math.max(Math.abs(P.min.x),Math.abs(P.max.x)),Math.max(Math.abs(P.min.y),Math.abs(P.max.y)),Math.max(Math.abs(P.min.z),Math.abs(P.max.z)));return{id:i,name:t,type:"frigate",faction:"light",root:p,subsystems:_,turretMuzzles:m,engineMeshes:h.engineMeshes,halfExtents:U,boundingRadius:Math.ceil(U.length()),hp:2e3,maxHp:2e3,shields:1200,maxShields:1200,destroyed:!1,brickColors:h.brickColors,updateAnimation:(w,T)=>{a.emissiveIntensity=2.7+Math.sin(T*5)*.35;const A=T%1.6/1.6,b=A<.06||A>.14&&A<.2;r.emissiveIntensity=b?3.4:.35,o.emissiveIntensity=1.5+Math.sin(T*1.1)*.1;for(const E of _)!E.destroyed&&E.beaconMaterial&&(E.beaconMaterial.emissiveIntensity=1.7+Math.sin(T*3.4+E.localPosition.x*.2)*.35)},dispose:()=>{p.traverse(w=>{w instanceof ve&&w.geometry.dispose()});for(const w of s)w.dispose()}}}function Bx(i,t,e){switch(i){case"dreadnought":return p2(t,e);case"carrier":return f2(t,e);case"frigate":return _2(t,e)}}const Fl=.25,Jd=.4;function v2(i,t,e,n){const s=(a,r,c)=>{const l=[];for(let u=0;u<a.length;u++){const d=a[u],f=a[(u+a.length-1)%a.length],h=r(d),p=r(f);if(h!==p){const _=(c-f[t])/(d[t]-f[t]);l.push([f[0]+(d[0]-f[0])*_,f[1]+(d[1]-f[1])*_])}h&&l.push(d)}return l};let o=s(i,a=>a[t]>=e,e);return o.length>=3&&(o=s(o,a=>a[t]<=n,n)),o}function Fr(i,t,e,n,s,o,a,r,c,l="xz",u=0){const d=s-n,f=r/2;let h=0;for(let p=t-d;p<e;p+=f,h++){const _=[[p,s],[p+f,s],[p+f+d,n],[p+d,n]],m=v2(_,0,t,e);if(m.length<3)continue;let g=1/0,S=-1/0;for(const x of m)g=Math.min(g,x[0]),S=Math.max(S,x[0]);if(!(S-g<.12))if(l==="xy")i.addPolygonPlate(0,0,u,m,a,{color:c[h%2],rot:[-Math.PI/2,0,0]});else{const x=l==="xz-along-z"?m.map(([M,I])=>[I,M]):m;i.addPolygonPlate(0,o,0,x,a,{color:c[h%2]})}}}function qa(i,t,e,n,s,o,a){const r=s*Jd*.5;i.addPolygonPlate(t+Math.cos(o)*r,e-Math.sin(o)*r/Jd,0,n,s,{color:a,rot:[0,0,Math.PI/2-o]})}function x2(i,t,e,n){const s=n?.throttle??.55,o=n?.boosting?1.5:1,a=1+Math.sin(e*13)*.05,r=t*(.72+s*.5)*o*a;for(const c of i){const l=c.material;l instanceof Pn&&(l.emissiveIntensity=r)}}function M2(i,t=0){i.updateMatrixWorld(!0);const e=new D;let n=0;return i.traverse(s=>{const o=s;if(!o.isMesh)return;const a=o.geometry.attributes.position;for(let r=0;r<a.count;r++)e.fromBufferAttribute(a,r).applyMatrix4(o.matrixWorld),n=Math.max(n,e.lengthSq())}),Math.sqrt(n)+t}const $a=[0,6,6];function th(i,t,e,n,s){const o=s?20:10;i.addCylinder(t,e,n,3.4,3.1,1.5,{color:"LIGHT_BLUISH_GRAY",studs:!1,segments:o}),i.addCylinder(t,e+1.5,n,2.8,2.8,1,{color:"DARK_BLUISH_GRAY",studs:!1,segments:o}),i.addBrick(t,e+2.5,n+.7,5.2,4.6,4,{color:"WHITE",studs:!1}),i.addSlope(t,e+2.5,n-2.5,5.2,1.8,4,{color:"WHITE"}),i.addTile(t,e+6.5,n+.7,1,4.6,{color:"BRIGHT_LIGHT_ORANGE"}),i.addPlate(t+1.6,e+6.5,n+1.6,2,2,{color:"LIGHT_BLUISH_GRAY",studs:s});for(const a of[-1,1])i.addBrick(t+a*2.7,e+3,n+.5,.3,4.2,3.2,{color:"DARK_TURQUOISE",studs:!1}),i.addBar(t+a*1.1,e+4.8,n-5.2,5.6,.36,{color:"GUNMETAL"}),i.addBar(t+a*1.1,e+4.8,n-7.8,.8,.48,{color:"FLAT_SILVER"}),i.addBar(t+a*1.1,e+4.8,n-3.1,1.4,.6,{color:"DARK_BLUISH_GRAY"});s&&(i.addSingleStud(t-1.4,e+6.5,n+.2,{color:"TRANS_LIGHT_BLUE",radius:.34}),i.addGrille(t,e+2.5,n+3.4,4,.9,{color:"DARK_BLUISH_GRAY"}))}function S2(i){const t=i==="hero",e=new ue({studScale:Fl,detail:i,seed:4101}),n=le("TRANS_LIGHT_BLUE",{emissive:2.5,unique:t}),s=["YELLOW","DARK_BLUISH_GRAY"],o=["BRIGHT_LIGHT_ORANGE","DARK_BLUISH_GRAY"],a=t?1.6:2.4;for(let p=0;p<5;p++){const _=-20+p*10;e.addBrick(_,-5,-17,10,6,3,{color:"LIGHT_BLUISH_GRAY",studs:!1}),e.addInvSlope(_,-5,-21,10,2,3,{color:"DARK_TURQUOISE"}),e.addBrick(_,-2,-18,10,8,4,{color:p%2?"WHITE":"LIGHT_BLUISH_GRAY",studs:!1}),e.addSlope(_,2,-21,10,2,3,{color:"WHITE"})}e.addTiledPanel(0,2,-17,50,6,3,{color:"WHITE",tileW:5,tileD:3,studRatio:t?.3:0,accentColor:"LIGHT_BLUISH_GRAY",accentRatio:.2});for(const p of[-1,1])e.addBrick(p*14,-6,-17.2,16,4,1,{color:"LIGHT_BLUISH_GRAY",studs:!1}),e.addBrick(p*14,-6.6,-17.2,10,2,.6,{color:"DARK_TURQUOISE",studs:!1}),t&&(e.addGrille(p*7.5,-5.4,-16,2,2,{color:"DARK_BLUISH_GRAY",rot:[Math.PI,0,0]}),e.addCylinder(p*20,-6,-18.5,.7,.7,1.5,{color:"WHITE",rot:[Math.PI,0,0],studs:!1}),e.addDome(p*20,-7.5,-18.5,.6,.5,{color:"TRANS_LIGHT_BLUE",rot:[Math.PI,0,0],segments:10,rings:3}));e.addBrick(0,-2.6,-22.15,9,.3,5.2,{color:"DARK_TURQUOISE",studs:!1});for(const[p,_]of[[-3,.85],[0,1.1],[3,.85]])e.addDome(p,0,-22.3,_,_*.8,{color:"TRANS_LIGHT_BLUE",rot:[-Math.PI/2,0,0],segments:t?14:8,rings:t?5:3});e.addDome(0,5,-16.5,1.6,1.1,{color:"WHITE",segments:t?16:8,rings:t?5:3});for(const p of[-1,1]){const _=p>0?17:-25;Fr(e,_,_+8,-19.8,-18,5,.6,a,s),t?Fr(e,_,_+8,-.75,.75,0,.3,a,s,"xy",-22):e.addBrick(_+4,-1.9,-22.15,8,.3,3.8,{color:"YELLOW",studs:!1})}for(const p of[-1,1]){const _=p*27.5;if(e.addBrick(_,-6.5,-18,5,9,12.5,{color:"DARK_TURQUOISE",studs:!1}),e.addInvSlope(_,-7.5,-18.5,4,8,1,{color:"DARK_TURQUOISE"}),e.addTile(_,6,-17.5,5,8,{color:"WHITE"}),e.addPlate(_,7,-15,3,2,{color:"LIGHT_BLUISH_GRAY",studs:t}),e.addSlope(_,6,-22,5,1,1,{color:"WHITE"}),Fr(e,_-2.5,_+2.5,-21.4,-19.8,7,.5,a,s),e.addBar(_,-.25,-22.9,1.4,1.15,{color:"DARK_BLUISH_GRAY"}),e.addBar(_,-.25,-23.9,1.8,.5,{color:"GUNMETAL"}),e.addBar(_,-.25,-24.8,.5,.64,{color:"FLAT_SILVER"}),e.addBrick(_+p*2.55,-2.5,-18,.2,6,5,{color:"YELLOW",studs:!1}),t){e.addBar(_,-.25,-23.6,.3,.72,{color:"BRIGHT_LIGHT_ORANGE"}),e.addGrille(_,-7.6,-15,3,2,{color:"DARK_BLUISH_GRAY",rot:[Math.PI,0,0]});for(let m=0;m<3;m++)e.addBrick(_+p*2.6,-5.5,-21+m*1.3,.2,.8,1.6,{color:"DARK_BLUISH_GRAY",studs:!1})}}e.addBrick(0,-6,-10.5,12,7,11,{color:"LIGHT_BLUISH_GRAY",studs:!1}),e.addTile(0,5,-10.5,12,7,{color:"WHITE"});for(const p of[-1,1])e.addBrick(p*6.05,-3,-10.5,.2,5,6,{color:"DARK_TURQUOISE",studs:!1});e.addFramedCanopy(0,6,-10.5,6,4,4.5,1.5,6,{frameColor:"WHITE",glassColor:"TRANS_LIGHT_BLUE",pilotColor:"BRIGHT_LIGHT_ORANGE"}),e.addCurvedSlope(0,6,-6,6,3,3,{color:"WHITE",rot:[0,Math.PI,0]}),e.addBrick(0,-6,7.5,14,29,10,{color:"LIGHT_BLUISH_GRAY",studs:!1}),e.addTiledPanel(0,4,8,12,28,2,{color:"WHITE",tileW:4,tileD:4,studRatio:t?.3:0,accentColor:"LIGHT_BLUISH_GRAY",accentRatio:.18}),e.addTile(0,6,15.5,2,13,{color:"DARK_TURQUOISE"});for(const p of[-1,1])e.addSlope(p*8,3,8,26,2,3,{color:"WHITE",rot:[0,-p*Math.PI*.5,0]});if(e.addBrick(0,-4,22.2,10,.4,7,{color:"DARK_BLUISH_GRAY",studs:!1}),t)for(let p=0;p<4;p++)e.addBrick(0,-3+p*1.6,22.5,8.6,.3,.6,{color:"GUNMETAL",studs:!1});for(const p of[-1,1]){const _=R=>R.map(([L,F])=>[L*p,F]),m=[6,-7],g=[24,12],S=g[0]-m[0],x=g[1]-m[1],M=Math.hypot(S,x),I=x/M,P=-S/M,U=1.5,w=R=>m[1]-P*U+(R-(m[0]-I*U))/S*x,T=22.9;e.addPolygonPlate(0,-1,0,_([m,g,[24,22],[6,22]]),2,{color:"LIGHT_BLUISH_GRAY"}),e.addPolygonPlate(0,1,0,_([[6,w(6)],[T,w(T)],[T,21],[6,21]]),2,{color:"WHITE"}),e.addPolygonPlate(0,-3,0,_([[6,w(6)],[16,w(16)],[16,21],[6,21]]),2,{color:"LIGHT_BLUISH_GRAY"});const A=Math.atan2(-I*p,-P),b=(m[0]+g[0])/2-I*U*.5,E=(m[1]+g[1])/2-P*U*.5;e.addSlope(p*b,1,E,M-.6,U,2,{color:"WHITE",rot:[0,A,0]});const y=10/(S/M),v=6+10/2+I*0-I*U*.5,C=m[1]+x*10/S/2-P*U*.5;e.addInvSlope(p*v,-3,C,y,U,2,{color:"LIGHT_BLUISH_GRAY",rot:[0,A,0]}),e.addPolygonPlate(0,3,0,_([[15,9],[21.5,15],[21.5,19.5],[15,19.5]]),.6,{color:"DARK_TURQUOISE"}),e.addPlate(p*9,3,6,3,6,{color:"LIGHT_BLUISH_GRAY",studs:t}),e.addPolygonPlate(0,3,0,_([[8,w(8)+.4],[20.5,w(20.5)+.4],[20.5,w(20.5)+1.3],[8,w(8)+1.3]]),.4,{color:"DARK_TURQUOISE"}),e.addPolygonPlate(0,-3.6,0,_([[8,w(8)+1.5],[15,w(15)+1.5],[15,19],[8,19]]),.6,{color:"DARK_TURQUOISE"});for(const[R,L]of[[6.2,8.5],[12.5,17.5],[21.5,24]])e.addTile(p*(R+L)/2,-1,22.6,L-R,1.2,{color:"LIGHT_BLUISH_GRAY"});Fr(e,p>0?12.6:-17.4,p>0?17.4:-12.6,19.6,20.9,3,.5,a,o);for(const R of[p*10.5,p*19.5])e.addBar(R,1,17,10,1.9,{color:"WHITE",segments:t?16:8}),e.addCylinder(R,1,12.05,1.9,.7,7,{color:"LIGHT_BLUISH_GRAY",rot:[-Math.PI/2,0,0],segments:t?16:8,studs:!1}),e.addBar(R,1,18.5,.6,2,{color:"DARK_TURQUOISE",segments:t?16:8}),e.addEngineNozzle(R,1,22,1.75,1.5,4.5,{outerColor:"DARK_BLUISH_GRAY",coreColor:"TRANS_LIGHT_BLUE",coreMaterialOverride:n,coreMaterialKey:"anvil_glow",ribs:2});const G=p*24.4;qa(e,G,-8,[[0,15],[0,22.6],[9.8,23.6],[9.8,19.4]],2.5,0,"WHITE"),qa(e,G,-8,[[9.8,19.4],[9.8,23.6],[11.6,23.8],[11.6,20.2]],2.5,0,"BRIGHT_LIGHT_ORANGE");const N=[[6,17.7],[6,23.2],[7.2,23.33],[7.2,18.23]];qa(e,G+p*.55,-8,N,.6,0,"DARK_TURQUOISE"),qa(e,G-p*.55,-8,N,.6,0,"DARK_TURQUOISE")}e.addInvSlope(0,-16,-10,13,4,10,{color:"LIGHT_BLUISH_GRAY"}),e.addInvSlope(0,-16,17,13,4,10,{color:"LIGHT_BLUISH_GRAY",rot:[0,Math.PI,0]}),e.addBrick(0,-7,3.5,10,23,1,{color:"BLACK",studs:!1});for(const p of[-1,1]){if(e.addBrick(p*5.75,-13,3.5,1.5,23,7,{color:"LIGHT_BLUISH_GRAY",studs:!1}),e.addBrick(p*6.7,-12,3.5,.4,21,7,{color:"DARK_BLUISH_GRAY",studs:!1}),t?Fr(e,-8,15,p*5.75-.75,p*5.75+.75,-13.4,.4,a,s,"xz-along-z"):e.addTile(p*5.75,-13.4,3.5,1.5,23,{color:"YELLOW"},.4),t)for(let m=0;m<5;m++)e.addBrick(p*6.95,-9.5,-5+m*4.5,.15,.5,2.5,{color:"GUNMETAL",studs:!1});const _=p*2.3;e.addBar(_,-7.8,3.5,22,.35,{color:"DARK_BLUISH_GRAY"});for(const m of[-3.5,3.5,10.5])e.addBrick(_,-11,m,.6,1.4,3.5,{color:"GUNMETAL",studs:!1}),e.addBar(_,-14,m,5,1,{color:"DARK_BLUISH_GRAY",segments:t?12:8}),e.addCylinder(_,-14,m-2.45,1,.25,4,{color:"YELLOW",rot:[-Math.PI/2,0,0],segments:t?12:8,studs:!1}),t&&(e.addBar(_,-14,m+2.6,.4,1.05,{color:"GUNMETAL"}),e.addBrick(_,-17,m+2.2,.2,1.2,6,{color:"GUNMETAL",studs:!1}),e.addBrick(_,-14.3,m+2.2,2.4,1.2,.6,{color:"GUNMETAL",studs:!1}))}let r=null;t?(r=new ue({studScale:Fl,detail:i,seed:4102}),th(r,0,0,0,t)):th(e,$a[0],$a[1],$a[2],t);const c=e.build("BrickAnvil"),l=c.group,u=e.getPartBoxes();let d=null;r&&(d=r.build("AnvilTurret").group,d.position.copy(e.toLocalPos(...$a)),l.add(d),d.updateMatrix(),u.push(...r.getPartBoxes(d.matrix)));const f=wi(u,.28*Fl);l.userData.brickPartCount=f.totalParts,l.userData.brickConnectivity=f,f.connected||console.warn(`[anvil] ${f.detachedCount} detached part(s) across ${f.componentCount} components`);const h=t?[n]:[];return{id:"anvil",root:l,muzzles:[e.toLocalPos(-27.5,-.25,-25.2),e.toLocalPos(27.5,-.25,-25.2)],torpedoMuzzles:[e.toLocalPos(-2.3,-14,-7.8),e.toLocalPos(2.3,-14,-7.8)],engineMeshes:c.engineMeshes,cockpitOffset:e.toLocalPos(0,8.6,-10.9),boundingRadius:M2(l),brickColors:["LIGHT_BLUISH_GRAY","WHITE","DARK_TURQUOISE","YELLOW","DARK_BLUISH_GRAY"].map(Le),updateAnimation:(p,_,m)=>{d&&(d.rotation.y=Math.sin(_*.55)*.9),x2(c.engineMeshes,2.5,_,m)},dispose:()=>{l.traverse(p=>{p instanceof ve&&p.geometry.dispose()});for(const p of h)p.dispose()}}}const Gl=.25,ur=.4,oa=Math.PI*2;function $o(i,t,e,n,s,o,a,r,c,l=0,u=.03){const d=(s-n)/ur,f=u/o,h=u/a;for(let p=0;p<r;p++){const _=l+p/r*oa,m=l+(p+1)/r*oa,g=[[o*Math.cos(_+f),o*Math.sin(_+f)],[a*Math.cos(_+h),a*Math.sin(_+h)],[a*Math.cos(m-h),a*Math.sin(m-h)],[o*Math.cos(m-f),o*Math.sin(m-f)]];i.addPolygonPlate(t,e,s,g,d,{color:typeof c=="function"?c(p):c,rot:[-Math.PI/2,0,0]})}}function Tf(i,t,e,n,s,o,a,r,c,l){const u=Math.cos(r),d=Math.sin(r),f=-d*c,h=u*c,p=[[o*u-f,o*d-h],[a*u-f,a*d-h],[a*u+f,a*d+h],[o*u+f,o*d+h]];i.addPolygonPlate(t,e,s,p,(s-n)/ur,{color:l,rot:[-Math.PI/2,0,0]})}function eh(i,t,e,n,s,o,a){const r=s*ur*.5;i.addPolygonPlate(t+Math.cos(o)*r,e-Math.sin(o)*r/ur,0,n,s,{color:a,rot:[0,0,Math.PI/2-o]})}function y2(i,t,e,n){const s=n?.throttle??.55,o=n?.boosting?1.5:1,a=1+Math.sin(e*15)*.05,r=t*(.72+s*.5)*o*a;for(const c of i){const l=c.material;l instanceof Pn&&(l.emissiveIntensity=r)}}function T2(i,t=0){i.updateMatrixWorld(!0);const e=new D;let n=0;return i.traverse(s=>{const o=s;if(!o.isMesh)return;const a=o.geometry.attributes.position;for(let r=0;r<a.count;r++)e.fromBufferAttribute(a,r).applyMatrix4(o.matrixWorld),n=Math.max(n,e.lengthSq())}),Math.sqrt(n)+t}const E2=6.6,A2=12.4,R2=4.9,nh=6.3,ih=11.2;function sh(i,t,e){$o(i,0,0,t-1,t+.9,4.05,4.72,e?16:10,s=>s%2?"ORANGE":"WHITE");const n=e?9:6;for(let s=0;s<n;s++)Tf(i,0,0,t-.7,t+.15,1.1,4.2,s/n*oa+.2,.36,"DARK_BLUISH_GRAY");i.addCylinder(0,0,t-1.2,1.5,.6,3.6/ur,{color:"LIGHT_BLUISH_GRAY",rot:[Math.PI/2,0,0],segments:e?16:10,studs:!1}),i.addCylinder(0,0,t+2.4,.6,.12,1.4,{color:"ORANGE",rot:[Math.PI/2,0,0],segments:e?12:8,studs:!1})}function b2(i){const t=i==="hero",e=new ue({studScale:Gl,detail:i,seed:3101}),n=le("TRANS_LIGHT_BLUE",{emissive:2.6,unique:t}),s={color:"TRANS_LIGHT_BLUE",materialOverride:n,materialKey:"dart_glow",isEngine:!0,studs:!1},o=t?24:12;for(const _ of[-1,1]){const m=_*12.5;e.addBrick(m,-2,4,3,26,4,{color:"WHITE",studs:!1}),e.addTile(m,-3,4,2,26,{color:"LIGHT_BLUISH_GRAY"}),e.addCurvedSlope(m+_,2,1.5,21,1,2,{color:"WHITE",rot:[0,-_*Math.PI*.5,0]}),e.addCurvedSlope(m-_,2,1.5,21,1,2,{color:"WHITE",rot:[0,_*Math.PI*.5,0]}),e.addTile(m,2,1.5,1,21,{color:"ORANGE"},2),e.addPlate(m,2,14.5,3,5,{color:"LIGHT_BLUISH_GRAY"}),e.addBrick(m,3,13,1,2,2,{color:"ORANGE",studs:!1}),t&&e.addGrille(m,3,16,2,1.6,{color:"DARK_BLUISH_GRAY"}),e.addTaperedWedge(m,-3,-12,3,1.7,6.4,3.4,6,{color:"WHITE",yFrontOffsetPlates:1.9}),e.addTaperedWedge(m,3.4,-12,1,.7,.6,.6,6,{color:"ORANGE",yFrontOffsetPlates:-1.1}),e.addTaperedWedge(m,-1.1,-16.5,1.7,.8,3.4,1.6,3,{color:"ORANGE",yFrontOffsetPlates:.9}),e.addInvSlope(m,-4,-7.5,2,3,1,{color:"LIGHT_BLUISH_GRAY"}),e.addBar(m,.6,-17.7,1.6,.46,{color:"DARK_BLUISH_GRAY"}),e.addBar(m,.6,-19.8,3.2,.28,{color:"GUNMETAL"}),e.addBar(m,.6,-21.3,.6,.38,{color:"FLAT_SILVER"}),e.addTaperedWedge(m,-3,18,3,2.4,7,5.6,2,{color:"WHITE",rot:[0,Math.PI,0],yFrontOffsetPlates:.7}),e.addEngineNozzle(m,.5,19,1.05,.9,4,{outerColor:"LIGHT_BLUISH_GRAY",coreColor:"TRANS_LIGHT_BLUE",coreMaterialOverride:n,coreMaterialKey:"dart_glow",ribs:1}),e.addBrick(m+_*1.53,-1.4,3,.16,18,2.2,{color:"DARK_TURQUOISE",studs:!1});const g=_*.52,S=m+_*1.05;if(eh(e,S,3.2,[[0,13],[0,19.8],[4.6,20.41],[4.6,16.83]],.8,g,"WHITE"),eh(e,S,3.2,[[4.6,16.83],[4.6,20.41],[6,20.6],[6,18]],.8,g,"ORANGE"),e.addBrick(m,-3.3,-8.6,3.3,.8,7.6,{color:"DARK_TURQUOISE",studs:!1}),t){e.addBrick(m,-4,-3.5,1.6,4,1,{color:"DARK_BLUISH_GRAY",studs:!1}),e.addGrille(m,-4,13,1.6,3,{color:"DARK_BLUISH_GRAY"}),e.addBrick(m+_*1.53,-1,15.2,.2,2.4,1.4,{color:"ORANGE",studs:!1});for(let x=0;x<3;x++)e.addBrick(m+_*1.56,.6,-5.4+x*1.2,.18,.7,.9,{color:"DARK_BLUISH_GRAY",studs:!1});e.addPlate(m,-4,8,2,4,{color:"LIGHT_BLUISH_GRAY",studs:!1}),e.addSingleStud(m,4.6,-7.2,{color:"TRANS_LIGHT_BLUE",radius:.26})}}for(const _ of[-1,1]){const m=_*8.3;e.addTiledPanel(m,-1,10,5.8,10,2,{color:"WHITE",tileW:2,tileD:2.5,studRatio:t?.45:.1,accentColor:"LIGHT_BLUISH_GRAY",accentRatio:.22}),e.addCurvedSlope(m,-1,4,5.8,2,2,{color:"WHITE"}),e.addTile(_*10,1,9.6,1,7.6,{color:"DARK_TURQUOISE"}),e.addSlope(_*6.4,1,9.6,1.6,5.4,2,{color:"DARK_TURQUOISE",rot:[0,-_*Math.PI*.5,0]}),e.addInvSlope(_*6.4,-3,9.6,1.6,5.4,2,{color:"DARK_TURQUOISE",rot:[0,-_*Math.PI*.5,0]}),e.addBrick(_*10.7,-1,4.6,1,2.6,2,{color:"ORANGE",studs:!1}),e.addTile(m,-1,15.6,5.8,1.2,{color:"LIGHT_BLUISH_GRAY"}),e.addTile(m,1,13.7,5.8,.6,{color:"ORANGE"}),e.addBar(m,-2.6,7,7,.8,{color:"LIGHT_BLUISH_GRAY"}),e.addBar(m,-2.6,3.4,.4,.58,{color:"BLACK"}),e.addCylinder(m,-2.6,3.5,.42,.06,2.2,{color:"ORANGE",rot:[-Math.PI/2,0,0],segments:t?10:6,studs:!1}),t&&e.addBrick(m,-3.9,9.5,.4,3,.8,{color:"DARK_BLUISH_GRAY",studs:!1})}e.addBrick(0,-3,2,4.4,12,6,{color:"WHITE",studs:!1}),e.addBrick(0,-4.2,2.5,3.4,11,1.2,{color:"LIGHT_BLUISH_GRAY",studs:!1}),e.addTaperedWedge(0,-3,-8.5,4.4,1,6,2,9,{color:"WHITE",yFrontOffsetPlates:1.4}),e.addTaperedWedge(0,-4.2,-7.5,3.4,1,1.2,.8,7,{color:"LIGHT_BLUISH_GRAY",yFrontOffsetPlates:1.9}),e.addTaperedWedge(0,-1.6,-13.5,1,.4,2,.8,1,{color:"ORANGE",yFrontOffsetPlates:.4});for(const _ of[-1,1])e.addBrick(_*2.25,-1.6,3,.14,7,2.6,{color:"DARK_TURQUOISE",studs:!1}),e.addPolygonPlate(0,-2.2,0,[[_*2.1,-9],[_*2.1,6],[_*3,6],[_*3,-2.5]],.6,{color:"LIGHT_BLUISH_GRAY"});e.addFramedCanopy(0,3,-1.6,3.8,2.4,4.4,.8,7,{frameColor:"WHITE",glassColor:"TRANS_LIGHT_BLUE",pilotColor:"ORANGE"}),e.addCurvedSlope(0,3,4.6,3.4,5,3,{color:"DARK_TURQUOISE",rot:[0,Math.PI,0]}),e.addBar(0,0,9,3.6,1.9,{color:"DARK_BLUISH_GRAY",segments:t?16:10}),$o(e,0,0,E2,A2,R2,nh,o,"DARK_TURQUOISE"),$o(e,0,0,6,6.8,4.75,6.5,o,"WHITE"),$o(e,0,0,12.2,13,4.8,6.45,o,"LIGHT_BLUISH_GRAY"),$o(e,0,0,9.2,9.8,6.2,6.42,o,"ORANGE"),$o(e,0,0,6.9,12.3,4.55,4.92,o,"DARK_BLUISH_GRAY");const a=t?8:6;for(let _=0;_<a;_++)Tf(e,0,0,7.2,7.9,1.8,5,_/a*oa+Math.PI/a,.3,"DARK_BLUISH_GRAY");if(e.addCylinder(0,0,9.6,4.6,4.6,1.25,{...s,rot:[Math.PI/2,0,0],segments:t?28:14}),t){const _=nh*Math.cos(Math.PI/o);for(let m=0;m<o;m++){const g=(m+.5)/o*oa;if(!(Math.abs(Math.sin(g))<.45))for(const S of[7.8,11.2])e.addSingleStud(_*Math.cos(g),_*Math.sin(g)/ur,S,{color:"DARK_TURQUOISE",rot:[0,0,g-Math.PI/2]})}e.addBrick(0,-17.2,9.6,2,4,1.4,{color:"LIGHT_BLUISH_GRAY",studs:!1})}let r=null,c=null;t?(c=new ue({studScale:Gl,detail:i,seed:3102}),sh(c,0,t)):sh(e,ih,t);const l=e.build("BrickDart"),u=l.group,d=e.getPartBoxes();c&&(r=c.build("DartSpinner").group,r.position.copy(e.toLocalPos(0,0,ih)),u.add(r),r.updateMatrix(),d.push(...c.getPartBoxes(r.matrix)));const f=wi(d,.28*Gl);u.userData.brickPartCount=f.totalParts,u.userData.brickConnectivity=f,f.connected||console.warn(`[dart] ${f.detachedCount} detached part(s) across ${f.componentCount} components`);const h=t?[n]:[];let p=0;return{id:"dart",root:u,muzzles:[e.toLocalPos(-12.5,.6,-21.7),e.toLocalPos(12.5,.6,-21.7)],torpedoMuzzles:[e.toLocalPos(-8.3,-2.6,2.6),e.toLocalPos(8.3,-2.6,2.6)],engineMeshes:l.engineMeshes,cockpitOffset:e.toLocalPos(0,5.4,-2.2),boundingRadius:T2(u),brickColors:["WHITE","DARK_TURQUOISE","ORANGE","LIGHT_BLUISH_GRAY"].map(Le),updateAnimation:(_,m,g)=>{if(r){const S=g?.throttle??.55;p+=_*(3+S*9)*(g?.boosting?1.6:1),r.rotation.z=p}y2(l.engineMeshes,2.6,m,g)},dispose:()=>{u.traverse(_=>{_ instanceof ve&&_.geometry.dispose()});for(const _ of h)_.dispose()}}}const Za=.25,oh=.4,io=22,ea=25,au=25.5,C2=1.4;function w2(i,t,e,n){const s=n?.throttle??.55,o=n?.boosting?1.55:1,a=1+Math.sin(e*14)*.05,r=t*(.72+s*.5)*o*a;for(const c of i){const l=c.material;l instanceof Pn&&(l.emissiveIntensity=r)}}function L2(i,t=0){i.updateMatrixWorld(!0);const e=new D;let n=0;return i.traverse(s=>{const o=s;if(!o.isMesh)return;const a=o.geometry.attributes.position;for(let r=0;r<a.count;r++)e.fromBufferAttribute(a,r).applyMatrix4(o.matrixWorld),n=Math.max(n,e.lengthSq())}),Math.sqrt(n)+t}function rh(i,t,e,n,s,o,a,r,c){const l=n-t,u=(s-e)*oh,d=Math.hypot(l,u);i.addBrick(t,e,o,a,r,d/oh,{color:c,studs:!1,rot:[0,0,-Math.atan2(l,u)]})}function ah(i,t,e){const n=[[-ea,-18.5,"WHITE"],[-18.5,-16.5,"MEDIUM_AZURE"],[-16.5,-8.5,"WHITE"],[-8.5,-6.5,"MEDIUM_AZURE"],[-6.5,6.5,"WHITE"],[6.5,8.5,"MEDIUM_AZURE"],[8.5,16.5,"WHITE"],[16.5,18.5,"MEDIUM_AZURE"],[18.5,ea,"WHITE"]];for(const[s,o,a]of n){const r=o-s,c=(s+o)/2;a==="WHITE"?i.addTiledPanel(c,t-1.5,-1.5,r,9,3,{color:a,tileW:r>8?4:r/2,tileD:3,studRatio:e?.22:0,accentColor:"LIGHT_BLUISH_GRAY",accentRatio:.12}):i.addBrick(c,t-1.5,-1.5,r,9,3,{color:a,studs:!1}),i.addSlope(c,t,-7,r,2,1.5,{color:a,crestStuds:.4}),i.addInvSlope(c,t-1.5,-7,r,2,1.5,{color:a,crestStuds:.4}),i.addTile(c,t-.5,4,r-.3,2,{color:a==="WHITE"?"LIGHT_BLUISH_GRAY":a})}if(e){i.addTile(0,t+1.5,2.6,ea*2-4,.4,{color:"DARK_BLUISH_GRAY"},.4);for(const s of[-1,1])i.addTile(s*11,t+1.5,-4.2,3,.6,{color:"ORANGE"},.4)}}function ch(i,t,e){for(const n of[-1,1])for(const s of[-1,1]){const o=n*au,a=s*io;if(i.addBar(o,a,t-11,4,1.05,{color:"DARK_BLUISH_GRAY",segments:e?14:8}),i.addBar(o,a,t-18.25,10.5,.62,{color:"DARK_BLUISH_GRAY",segments:e?12:8}),i.addBar(o,a,t-24.4,1.8,.86,{color:"FLAT_SILVER",segments:e?12:8}),i.addBar(o,a,t-23.2,.5,.92,{color:"ORANGE",segments:e?12:8}),e){for(const r of[-14.5,-16.5,-18.5])i.addBar(o,a,t+r,.35,.74,{color:"LIGHT_BLUISH_GRAY",segments:12});i.addBar(o,a,t-25.45,.3,.5,{color:"GUNMETAL",segments:10})}}}function P2(i){const t=i==="hero",e=new ue({studScale:Za,detail:i,seed:5101}),n=le("TRANS_LIGHT_BLUE",{emissive:2.6,unique:t});ah(e,io,t),ah(e,-io,t);for(const h of[-1,1]){e.addBrick(h*ea,-18,-1,.8,3.2,36,{color:"LIGHT_BLUISH_GRAY",studs:!1}),e.addBar(h*ea,0,-2.75,14.4,.42,{color:"ORANGE",axis:"y",segments:t?10:6});for(const p of[-1,1]){const _=h*au,m=p*io-4.5;e.addBrick(_,m,-3,3.4,12,9,{color:"DARK_BLUISH_GRAY",studs:!1}),e.addTaperedWedge(_,m+1,4.5,3.4,2,7,4,3,{color:"DARK_BLUISH_GRAY",rot:[0,Math.PI,0],yFrontOffsetPlates:1.5}),e.addBrick(_,m-.3,-8.6,3.7,.8,9.6,{color:"ORANGE",studs:!1}),e.addTile(_,p>0?m+9:m-1,-2.5,2.6,8,{color:"WHITE"}),t&&(e.addGrille(_,p>0?m+10:m-1,1.5,2,2,{color:"GUNMETAL",rot:p>0?void 0:[Math.PI,0,0]}),e.addBrick(_+h*1.75,m+3,-3,.15,7,3,{color:"MEDIUM_AZURE",studs:!1}))}}for(const h of[-1,1])for(const p of[-1,1])rh(e,h*3,p*6,h*10,p*(io-.5),-2,1.2,6,"LIGHT_BLUISH_GRAY"),rh(e,h*3,p*6,h*10,p*(io-.5),-5.1,1.3,.6,"ORANGE");e.addBrick(0,-11,3,9,30,8,{color:"LIGHT_BLUISH_GRAY",studs:!1}),e.addBrick(0,-3,3,9,30,10,{color:"WHITE",studs:!1}),e.addTile(0,7,-9,7,6,{color:"WHITE"},2),e.addTiledPanel(0,7,6,7,24,2,{color:"WHITE",tileW:3.5,tileD:3,studRatio:t?.3:0,accentColor:"LIGHT_BLUISH_GRAY",accentRatio:.15}),e.addTile(0,9,7,2,18,{color:"MEDIUM_AZURE"});for(const h of[-1,1])e.addCurvedSlope(h*4,7,3,30,1,2,{color:"WHITE",rot:[0,-h*Math.PI*.5,0]}),e.addCurvedSlope(h*4,-12,3,28,1,1,{color:"LIGHT_BLUISH_GRAY",inverted:!0,rot:[0,-h*Math.PI*.5,0]}),e.addBrick(h*4.55,-2.2,4,.12,22,1.6,{color:"MEDIUM_AZURE",studs:!1}),e.addBrick(h*4.55,-5.4,12,.12,6,1.2,{color:"ORANGE",studs:!1});e.addTile(0,-12,3,7,28,{color:"LIGHT_BLUISH_GRAY"});for(const h of[-1,1]){const p=h*5.1;if(e.addBrick(p,-4,2,1.4,14,7,{color:"LIGHT_BLUISH_GRAY",studs:!1}),e.addTaperedWedge(p,-4,-7.5,1.4,.6,7,4,5,{color:"LIGHT_BLUISH_GRAY",yFrontOffsetPlates:1.5}),e.addTaperedWedge(p,-4,11.5,1.4,.6,7,4,5,{color:"LIGHT_BLUISH_GRAY",rot:[0,Math.PI,0],yFrontOffsetPlates:1.5}),e.addBrick(p+h*.72,-1.2,2,.12,12,1.4,{color:"MEDIUM_AZURE",studs:!1}),t){e.addGrille(p+h*.7,-3.4,6.5,1.4,3,{color:"DARK_BLUISH_GRAY",rot:[0,0,-h*Math.PI*.5]});for(let _=0;_<3;_++)e.addBrick(p+h*.75,1.2,-3+_*1.4,.12,.8,1,{color:"DARK_BLUISH_GRAY",studs:!1})}}e.addPolygonPlate(.45,-12,0,[[0,4],[0,16],[-2.4,17],[-2.4,10.5]],2.25,{color:"DARK_BLUISH_GRAY",rot:[0,0,Math.PI/2]}),e.addPolygonPlate(.45,-12,0,[[-2.4,10.5],[-2.4,17],[-3.1,17.3],[-3.1,12.4]],2.25,{color:"ORANGE",rot:[0,0,Math.PI/2]}),e.addDome(0,9,-3.5,1.1,.9,{color:"WHITE",segments:t?14:8,rings:t?4:3}),e.addTaperedWedge(0,-3,-17,9,3,12,3.5,10,{color:"WHITE",yFrontOffsetPlates:1}),e.addTaperedWedge(0,-11,-17,9,3,8,2,10,{color:"LIGHT_BLUISH_GRAY",yFrontOffsetPlates:7}),e.addTaperedWedge(0,-4,-22.75,3,1.2,5.5,2,1.5,{color:"ORANGE",yFrontOffsetPlates:1.6}),e.addFramedCanopy(0,9,-10,6,3.8,5,1,6,{frameColor:"WHITE",glassColor:"TRANS_LIGHT_BLUE",pilotColor:"ORANGE"});for(const h of[-1,1])e.addBar(h*3.1,-7,-12.4,4,1.05,{color:"DARK_BLUISH_GRAY",segments:t?14:8}),e.addBar(h*3.1,-7,-14.45,.2,.75,{color:"BLACK",segments:t?12:8}),e.addBar(h*3.1,-7,-13.9,.4,1.15,{color:"ORANGE",segments:t?14:8});e.addBrick(0,-10,20,10,4,18,{color:"DARK_BLUISH_GRAY",studs:!1}),e.addBrick(0,-10.4,18.3,10.4,.6,18.8,{color:"ORANGE",studs:!1}),e.addSlope(0,8,20,10,4,2,{color:"WHITE",rot:[0,Math.PI,0]});for(const h of[-1,1])e.addEngineNozzle(h*2.25,-1,22,2.1,1.85,7.5,{outerColor:"LIGHT_BLUISH_GRAY",coreColor:"TRANS_LIGHT_BLUE",coreMaterialOverride:n,coreMaterialKey:"halberd_glow",ribs:2});if(t){e.addGrille(0,9,14,4,3,{color:"DARK_BLUISH_GRAY"});for(const h of[-1,1])e.addGrille(h*4.5,-1,15.5,1.6,3,{color:"DARK_BLUISH_GRAY",rot:[0,0,-h*Math.PI*.5]});e.addSingleStud(0,9.4,-2,{color:"ORANGE",radius:.35})}let s=null;t?(s=new ue({studScale:Za,detail:i,seed:5102}),ch(s,0,t)):ch(e,0,t);const o=e.build("BrickHalberd"),a=o.group,r=e.getPartBoxes();let c=null;s&&(c=s.build("HalberdBarrels").group,a.add(c),c.updateMatrix(),r.push(...s.getPartBoxes(c.matrix)));const l=wi(r,.28*Za);a.userData.brickPartCount=l.totalParts,a.userData.brickConnectivity=l,l.connected||console.warn(`[halberd] ${l.detachedCount} detached part(s) across ${l.componentCount} components`);const u=t?[n]:[];let d=0;const f=(h,p)=>e.toLocalPos(h*au,p*io,-25.7);return{id:"halberd",root:a,muzzles:[f(-1,1),f(1,1),f(-1,-1),f(1,-1)],torpedoMuzzles:[e.toLocalPos(-3.1,-7,-14.7),e.toLocalPos(3.1,-7,-14.7)],engineMeshes:o.engineMeshes,cockpitOffset:e.toLocalPos(0,12,-10.4),boundingRadius:L2(a),brickColors:["WHITE","MEDIUM_AZURE","DARK_BLUISH_GRAY","ORANGE","LIGHT_BLUISH_GRAY"].map(Le),updateAnimation:(h,p,_)=>{if(c){const m=Math.min(1,Math.max(0,_?.fireRecoil??0));d=m>d?m:d+(m-d)*Math.min(1,h*9),c.position.z=d*C2*Za}w2(o.engineMeshes,2.6,p,_)},dispose:()=>{a.traverse(h=>{h instanceof ve&&h.geometry.dispose()});for(const h of u)h.dispose()}}}const Qa=.25,Se=_e,Wn=Math.PI*.5,I2=-.3;class D2{origin;quat;constructor(t,e,n,s){this.origin=new D(t,e*Se,n),this.quat=s.clone()}pos(t,e,n){const s=new D(t,e*Se,n).applyQuaternion(this.quat).add(this.origin);return[s.x,s.y/Se,s.z]}rot(t){const e=this.quat.clone();t&&e.multiply(new Re().setFromEuler(new en(t[0],t[1],t[2],"YXZ")));const n=new en().setFromQuaternion(e,"YXZ");return[n.x,n.y,n.z]}}const ao=[{z:-27,hw:.36,bot:-1,top:.9},{z:-22,hw:.95,bot:-2.2,top:2},{z:-17,hw:1.6,bot:-3.3,top:3.1},{z:-12,hw:2.3,bot:-4.5,top:4.1},{z:-6,hw:2.85,bot:-5.3,top:4.8},{z:-1,hw:3,bot:-5.6,top:5},{z:16,hw:3,bot:-5.6,top:5},{z:21,hw:2.8,bot:-5.2,top:4.6},{z:24.5,hw:2.3,bot:-4.2,top:3.8}];function Oi(i){const t=ao;if(i<=t[0].z)return t[0];for(let e=0;e<t.length-1;e++){const n=t[e],s=t[e+1];if(i<=s.z){const o=(i-n.z)/(s.z-n.z);return{z:i,hw:n.hw+(s.hw-n.hw)*o,bot:n.bot+(s.bot-n.bot)*o,top:n.top+(s.top-n.top)*o}}}return t[t.length-1]}function zo(i,t,e,n,s,o=0){const a=[t,...ao.map(r=>r.z).filter(r=>r>t+.05&&r<e-.05),e];for(let r=0;r<a.length-1;r++){const c=a[r],l=a[r+1],u=n(Oi(c)),d=n(Oi(l));i.addTaperedWedge(o,d.y0,(c+l)*.5,d.hw*2,u.hw*2,d.y1-d.y0,u.y1-u.y0,l-c,{...s,yFrontOffsetPlates:u.y0-d.y0})}}function U2(i,t,e,n){const s=n?.throttle??.55,o=n?.boosting?1.5:1,a=1+Math.sin(e*17)*.05,r=t*(.75+s*.5)*o*a;for(const c of i){const l=c.material;l instanceof Pn&&(l.emissiveIntensity=r)}}function B2(i){i.updateMatrixWorld(!0);const t=new Nt().copy(i.matrixWorld).invert(),e=new D;let n=0;return i.traverse(s=>{const o=s;if(!o.isMesh)return;const a=o.geometry.attributes.position,r=new Nt().multiplyMatrices(t,o.matrixWorld);for(let c=0;c<a.count;c++)e.fromBufferAttribute(a,c).applyMatrix4(r),n=Math.max(n,e.lengthSq())}),Math.sqrt(n)}const ja=(i,t,e)=>Math.min(e,Math.max(t,i));function N2(i){const t=i==="hero",e=new ue({studScale:Qa,detail:i,seed:4242,studSegments:t?12:6}),n=le("TRANS_LIGHT_BLUE",{emissive:2.6,unique:t}),s={color:"WHITE",studs:!1},o={color:"LIGHT_BLUISH_GRAY",studs:!1},a={color:"DARK_BLUISH_GRAY",studs:!1},r={color:"DARK_TURQUOISE",studs:!1},c={color:"ORANGE",studs:!1},l={color:"GUNMETAL",studs:!1},u={color:t?"FLAT_SILVER":"LIGHT_BLUISH_GRAY",studs:!1},d={color:"BLACK",studs:!1},f={color:"TRANS_LIGHT_BLUE",studs:!1},h=[{f0:0,f1:.17,inset:K=>Math.min(.95,K*.34),color:"LIGHT_BLUISH_GRAY"},{f0:.17,f1:.31,inset:K=>Math.min(.38,K*.14),color:"LIGHT_BLUISH_GRAY"},{f0:.31,f1:.69,inset:()=>0,color:"WHITE"},{f0:.69,f1:.84,inset:K=>Math.min(.38,K*.14),color:"WHITE"},{f0:.84,f1:1,inset:K=>Math.min(.95,K*.34),color:"WHITE"}],p=ao[0].z,_=ao[ao.length-1].z;for(const K of h)zo(e,p,_,st=>{const St=st.top-st.bot;return{y0:st.bot+St*K.f0,y1:st.bot+St*K.f1,hw:st.hw-K.inset(st.hw)}},{color:K.color,studs:!1});const m=K=>({y0:K.top,y1:K.top+.45,hw:.55});zo(e,-26.6,-12.2,m,r),zo(e,-2.6,11.4,m,r);const g=K=>{const st=K.top-K.bot,St=K.bot+st*.69;return{y0:St-.18,y1:St+.18,hw:K.hw+.05}};zo(e,-24.5,-4,g,r),t&&zo(e,-3.6,22,g,a);const S=(ao[0].bot+ao[0].top)*.5;e.addCylinder(0,S,-26.6,.34,.3,1.2/Se,{...o,rot:[-Wn,0,0]}),e.addCylinder(0,S,-27.4,.17,.08,1.3/Se,{...u,rot:[-Wn,0,0]});const x=Oi(_),M=(x.bot+x.top)*.5;e.addTaperedWedge(0,x.bot+1.4,_+.7,3.6,2,5.2,2.6,1.6,{...s,yFrontOffsetPlates:1.2,rot:[0,Math.PI,0]}),e.addCylinder(0,M+.4,_+1.3,.55,.3,.9/Se,{...a,rot:[Wn,0,0],segments:t?12:6}),t&&e.addGrille(0,x.top-.6,_-1.6,1.6,1.6,{color:"DARK_BLUISH_GRAY"}),zo(e,-17.6,-7,K=>({y0:K.bot-1.7,y1:K.bot+.4,hw:Math.min(1.5,K.hw*.72)}),o);const P=Oi(-17.6).bot-.75;for(const K of[-1,1])e.addTurbineIntake(K*.72,P,-17,.46,.44,3,{outerColor:"DARK_BLUISH_GRAY",boreColor:"BLACK",vaneColor:"GUNMETAL",vanes:0,segments:t?12:8});const U=-9.6,w=1.85,T=2.8,A=7.5,b=Oi(U).top+.25,E=K=>{if(K<=U){const st=(U-K)/T;return w*Math.sqrt(Math.max(0,1-st*st))}return w+(.32-w)*((K-U)/A)},y=[-11.9,-11,-10.2,-9,-7,-5,-3.4];for(let K=0;K<y.length-1;K++){const st=y[K],St=y[K+1],Ot=Oi(st),yt=Oi(St),Zt=2*ja(E(st)-.35,.15,1.3),Lt=2*ja(E(St)-.35,.15,1.3);e.addTaperedWedge(0,yt.top,(st+St)*.5,Lt,Zt,.5,.5,St-st,{...d,yFrontOffsetPlates:Ot.top-yt.top})}e.addDome(0,b,U,w,T,{...f,rot:[-Wn,0,0],segments:t?20:10,rings:t?7:4}),e.addCylinder(0,b,U,w,.32,A/Se,{...f,rot:[Wn,0,0],segments:t?20:10});const v=K=>{if(K<=U){const St=(U-K)/T;return b+w*Math.sqrt(Math.max(0,1-St*St))/Se}const st=(K-U)/A;return b+(w+(.32-w)*st)/Se},C=[-12.1,-11.2,-10.3,U,-6,-2.6];for(let K=0;K<C.length-1;K++)lh(e,[0,v(C[K])+.1,C[K]],[0,v(C[K+1])+.1,C[K+1]],.3,s);const G=t?6:4;for(let K=0;K<G;K++){const st=K/G*Math.PI,St=(K+1)/G*Math.PI,Ot=w+.06;lh(e,[Math.cos(st)*Ot,b+Math.sin(st)*Ot/Se,U],[Math.cos(St)*Ot,b+Math.sin(St)*Ot/Se,U],.28,s)}if(t&&(e.addBrick(0,b+.2,-7.9,1.3,.6,4,a),e.addDome(0,b+1.4,-8.7,.6,.62,{...s,fullSphere:!0,segments:10,rings:4}),e.addSingleStud(0,b+.4,-11.2,{color:"TRANS_LIGHT_BLUE",materialOverride:n,materialKey:"kestrel_engine",isEngine:!0,radius:.22})),t){const K=Oi(4).top;for(const st of[-1,1]){e.addGrille(st*1.3,K,-.4,1,2.4,{color:"DARK_BLUISH_GRAY"}),e.addTile(st*1.3,K,3.4,1,3.6,o),e.addPlate(st*1.3,K,7.6,1,3,{color:"LIGHT_BLUISH_GRAY"}),e.addBrick(st*3.06,-2,1,.2,7,3,o);for(let St=0;St<3;St++)e.addBrick(st*3.06,-1.6+St*.9,6.2,.2,2.2,.5,a);e.addBrick(st*(Oi(-18).hw+.02),-.4,-18.5,.16,3.2,.8,a)}e.addTile(0,-5.85,-.5,1.8,6,a,.25),e.addTile(0,-5.85,8.5,1.8,6,a,.25);for(const st of[-1,1])e.addTile(st*1.55,-5.85,3.6,.9,3,o,.25),e.addTile(st*1.55,-5.85,12.6,.9,2.4,a,.25);e.addPolygonPlate(.1,-5.85,0,[[0,4.4],[-1.1,5.6],[-1.1,6.2],[0,6.4]],.5,{...o,rot:[0,0,Wn]}),e.addCylinder(0,Oi(9).top+.45,8.4,.13,.07,1.3/Se,u)}const N=-.8,R=1.6;for(const K of[-1,1]){const st=K*4;e.addTurbineIntake(st,N,9.6,R,R-.1,4,{outerColor:"DARK_BLUISH_GRAY",boreColor:"BLACK",vaneColor:"GUNMETAL",vanes:7,segments:t?20:10}),e.addCylinder(st,N,21,R,R,(21-9.6)/Se,{...s,rot:[-Wn,0,0],segments:t?20:10}),e.addCylinder(st,N,11.2,R+.07,R+.07,.6/Se,{...r,rot:[-Wn,0,0],segments:t?20:10}),e.addCylinder(st,N,21.6,R+.08,R+.08,1.6/Se,{...o,rot:[-Wn,0,0],segments:t?20:10}),e.addCylinder(st,N,23.2,R-.05,R+.02,1.6/Se,{...a,rot:[-Wn,0,0],segments:t?20:10}),e.addEngineNozzle(st,N,23.1,R-.08,R-.26,8.5,{outerColor:"DARK_BLUISH_GRAY",coreColor:"TRANS_LIGHT_BLUE",coreMaterialOverride:n,coreMaterialKey:"kestrel_engine",coreEmissive:2.6,ribs:2,segments:t?20:10}),t&&(e.addPlate(st,N+R/Se-.3,16.8,1,3,{color:"DARK_BLUISH_GRAY"}),e.addPlate(st,N+R/Se-.3,13,1,2,{color:"LIGHT_BLUISH_GRAY"}),e.addBrick(st,N-R/Se-.25,15,.8,8,.5,a),e.addBar(K*3.05,N+3.1,12.4,8.4,.17,{...o,axis:"z"}))}const L=Vs.degToRad(25),F=Vs.degToRad(6),Y=19.6,H=20.5,k=K=>8-K*Math.tan(L),z=K=>19.5-K*(14.9/Y),q=[];for(const K of[-1,1]){const st=new D2(K*2.4,-1.2,0,new Re().setFromAxisAngle(new D(0,0,1),-K*F)),St=st.rot(),Ot=Kt=>Kt.map(([Yt,Vt])=>[K*Yt,Vt]),yt=(Kt,Yt,Vt,se)=>{const[Ge,ui,Wi]=st.pos(0,Yt,0);e.addPolygonPlate(Ge,ui,Wi,Ot(Kt),Vt,{...se,rot:St})},Zt=(Kt,Yt,Vt,se)=>[[Kt,k(Kt)+Vt],[Yt,k(Yt)+Vt],[Yt,k(Yt)+se],[Kt,k(Kt)+se]],Lt=(Kt,Yt,Vt,se)=>[[Kt,k(Kt)+Vt],[Yt,k(Yt)+Vt],[Yt,z(Yt)-se],[Kt,z(Kt)-se]],jt=(Kt,Yt,Vt,se)=>[[Kt,z(Kt)-Vt],[Yt,z(Yt)-Vt],[Yt,z(Yt)-se],[Kt,z(Kt)-se]];yt(Zt(0,Y,0,1.5),-1,2,r),yt(Lt(0,Y,1.5,1.3),-1,2,s),yt(jt(0,9.6,1.3,0),-.8,1.5,o),yt(jt(9.8,Y,1.3,0),-.8,1.5,o);const Z=[[.6,6.6],[6.8,12.6],[12.8,18.8]];for(const[Kt,Yt]of Z)yt(Zt(Kt,Yt,.35,2.6),1,1,r),yt(Lt(Kt,Yt,2.6,1.7),1,1,s);yt(jt(.6,18.8,1.7,1.3),.6,.7,a),yt(Lt(.6,7.6,3,2.2),2,1,s),yt(Zt(.6,7.6,.9,3),2,.6,r),yt(Lt(0,6.6,1.8,2),-2.2,.6,o);{const Yt=k(15.8)+3,Vt=z(15.8)-1.9,se=1.9,Ge=.9;yt([[15.8,Yt],[15.8,Yt+1.1],[15.8-se+Ge,Vt+(k(15.8-se)-k(15.8))],[15.8-se,Vt+(k(15.8-se)-k(15.8))]],2,.5,c),yt([[15.8,Yt],[15.8+se,Vt+(k(15.8+se)-k(15.8))],[15.8+se-Ge,Vt+(k(15.8+se)-k(15.8))],[15.8,Yt+1.1]],2,.5,c)}if(yt(Lt(1,9,2,1.8),-1.6,.6,o),yt(Lt(9.3,17.6,2,1.8),-1.6,.6,o),t){const[Kt,Yt,Vt]=st.pos(K*5.6,3,13.6);e.addPlate(Kt,Yt,Vt,2,3,{color:"LIGHT_BLUISH_GRAY",rot:St});const[se,Ge,ui]=st.pos(K*10.2,2,k(10.2)+5);e.addPlate(se,Ge,ui,2,2,{color:"LIGHT_BLUISH_GRAY",rot:St});const[Wi,qn,Ys]=st.pos(K*5.6,3,k(5.6)+4.4);e.addGrille(Wi,qn,Ys,1.4,1.8,{color:"DARK_BLUISH_GRAY",rot:St});for(const _r of[5,13]){const[ua,go,da]=st.pos(K*_r,-2.4,z(_r)-1);e.addTaperedWedge(ua,go,da,.7,.3,1.4,.4,3.2,{...a,rot:St})}}if(t){const Yt=k(12.7)+.4,Vt=z(12.7)-1.5,[se,Ge,ui]=st.pos(K*12.7,2,(Yt+Vt)*.5);e.addBrick(se,Ge,ui,.22,Vt-Yt,1.2,{...o,rot:St})}const At=K*H,ot=(Kt,Yt,Vt,se,Ge,ui=!0)=>{const[Wi,qn,Ys]=st.pos(At,0,Kt);e.addCylinder(Wi,qn,Ys,Yt,Vt,se/Se,{...Ge,rot:st.rot([ui?-Wn:Wn,0,0]),segments:t?16:8})},mt=1.1;ot(6.4,mt,mt,9.8,s),ot(-3.4,mt,.5,2.2,s),ot(6.4,mt-.05,.5,1.4,a,!1),ot(-1.6,mt+.06,mt+.06,.7,c),ot(1.6,mt+.05,mt+.05,.45,o),ot(4.6,mt+.05,mt+.05,.45,o),ot(-5,.5,.42,3,a),ot(-5.4,.26,.26,8.8,l),ot(-14,.38,.38,1.6,u),t&&(ot(-9,.34,.34,.4,a),ot(-11.6,.34,.34,.4,a));{const[Yt,Vt,se]=st.pos(At+K*0+.1,mt/Se-.3,0);e.addPolygonPlate(Yt,Vt,se,[[0,3.2],[1.3,5.4],[1.3,6.4],[0,6.6]],.5,{...c,rot:st.rot([0,0,Wn])})}const[Ut,Dt,Jt]=st.pos(At,0,-15.7);q.push(e.toLocalPos(Ut,Dt,Jt))}const J=Oi(16).top+.45,j=8.6,rt=K=>10.5+K*(10/j),ft=22.5,vt=2,dt=[0,0,Wn],lt=(K,st,St,Ot,yt)=>{yt.addPolygonPlate(St+st*Se/2,J,0,K,st,{...Ot,rot:dt})};lt([[0,rt(0)],[j,rt(j)],[j,rt(j)+.9],[0,rt(0)+1.1]],vt,0,r,e),lt([[0,rt(0)+1.1],[j,rt(j)+.9],[j,ft],[0,ft]],vt,0,s,e);const gt=[[3,rt(3)+1.5],[7.6,rt(7.6)+1.3],[7.6,rt(7.6)+2.5],[3,rt(3)+3.1]],V=[[.25,rt(.25)+1.6],[2.2,rt(2.2)+1.6],[2.2,ft-.35],[.25,ft-.35]];for(const K of[-1,1]){const st=K*(vt*Se/2+.06);lt(gt,.3,st,c,e),t&&lt(V,.3,st,o,e)}e.addBrick(0,J+j/Se,(rt(j)+ft)*.5+.2,.8,ft-rt(j)-.2,.6,o),e.addTaperedWedge(0,J,9,.8,.6,3.2,.25,6.4,r),e.addTaperedWedge(0,J,17.6,1.5,1,2.4,2.4,9.2,s);const Ct=e.build("BrickKestrel"),_t=Ct.group,Mt=e.getPartBoxes(),xt=[...Ct.engineMeshes],Gt=new ue({studScale:Qa,detail:i,seed:778}),Rt=1.5;Gt.addPolygonPlate(Rt*Se/2,0,0,[[0,0],[j,0],[j,2],[0,2.7]],Rt,{...s,rot:dt}),Gt.addPolygonPlate((Rt+.4)*Se/2,0,0,[[j-1.1,0],[j,0],[j,2],[j-1.1,2.1]],Rt+.4,{...c,rot:dt});const W=Gt.build("BrickKestrelRudder"),B=new Xe;B.name="KestrelRudder",B.position.copy(e.toLocalPos(0,J,ft+.05)),B.add(W.group),_t.add(B),B.updateMatrix(),Mt.push(...Gt.getPartBoxes(B.matrix));const nt=[];for(const K of[-1,1]){const st=new ue({studScale:Qa,detail:i,seed:800+K}),St=[[K*-.8,-2],[K*3.4,.1],[K*3.4,1.1],[K*-.8,1.9]];st.addPolygonPlate(0,-.5,0,St,1,r),st.addPolygonPlate(0,.5,0,[[K*.2,0],[K*2.6,.7],[K*2.6,1.2],[K*.2,1.5]],.4,s);const Ot=st.build(`BrickKestrelCanard_${K}`),yt=new Xe;yt.name=K<0?"KestrelCanardL":"KestrelCanardR",yt.position.copy(e.toLocalPos(K*1.9,-.2,-13.8)),yt.add(Ot.group),_t.add(yt),yt.updateMatrix(),Mt.push(...st.getPartBoxes(yt.matrix)),nt.push({pivot:yt,side:K})}const Q=new D(0,I2,0),tt=new Xe;tt.name="Kestrel",_t.position.copy(Q),tt.add(_t);const $=wi(Mt,.28*Qa);tt.userData.brickConnectivity=$,$.connected||console.warn(`[kestrel] ${$.detachedCount} detached part(s) across ${$.componentCount} components`);const pt=[-1,1].map(K=>e.toLocalPos(K*.72,P,-18.4).add(Q));for(const K of q)K.add(Q);const ut=B2(tt)*1.02;let ht=0,Tt=0;return{id:"kestrel",root:tt,muzzles:q,torpedoMuzzles:pt,engineMeshes:xt,cockpitOffset:e.toLocalPos(0,b+2.4,-8.8).add(Q),boundingRadius:ut,brickColors:["WHITE","LIGHT_BLUISH_GRAY","DARK_TURQUOISE","DARK_BLUISH_GRAY","ORANGE"].map(Le),updateAnimation:(K,st,St)=>{const Ot=St?.bankAngle??0,yt=Math.min(1,K*6),Zt=Math.sin(st*.9)*.03;ht+=(ja(-Ot*.45,-.4,.4)+Zt-ht)*yt,Tt+=(ja(Ot*.35,-.3,.3)-Tt)*yt,B.rotation.y=ht;for(const Lt of nt)Lt.pivot.rotation.x=Lt.side*Tt+Zt*.5;U2(xt,2.6,st,St)},dispose:()=>{tt.traverse(K=>{K instanceof ve&&K.geometry.dispose()}),t&&n.dispose()}}}function lh(i,t,e,n,s){const o=new D(t[0],t[1]*Se,t[2]),a=new D(e[0],e[1]*Se,e[2]),r=a.clone().sub(o),c=r.length();if(c<.02)return;r.divideScalar(c);const l=new Re().setFromUnitVectors(new D(0,0,1),r),u=new en().setFromQuaternion(l,"YXZ"),d=n,f=o.clone().add(a).multiplyScalar(.5).sub(new D(0,d/2,0).applyQuaternion(l));i.addBrick(f.x,f.y/Se,f.z,n,c+n*.5,d/Se,{...s,studs:!1,rot:[u.x,u.y,u.z]})}const Ol=.25,He=_e,Ni=Math.PI*.5,ra=34,aa=-30,Cu=2,Rc=1.7,Zo=i=>aa+(Cu-aa)*Math.pow(Math.min(1,Math.abs(i)/ra),Rc),Ja=i=>{const t=(Cu-aa)*Rc/ra*Math.pow(Math.max(1e-4,i/ra),Rc-1),e=Math.hypot(1,t);return[-t/e,1/e]},F2=[[34,2],[27,4.2],[20,7],[13.5,10.6],[9,13.6],[3,15.2]];function G2(i){const t=[];for(let n=0;n<=i;n++){const s=ra*Math.pow(n/i,1.25);t.push([s,Zo(s)])}for(const n of F2.slice(1))t.push(n);const e=[];for(let n=t.length-1;n>=1;n--)e.push([-t[n][0],t[n][1]]);return[...t,...e]}function O2(i,t,e,n){const s=n[0]-e[0],o=n[1]-e[1],a=s*s+o*o||1,r=Math.max(0,Math.min(1,((i-e[0])*s+(t-e[1])*o)/a));return Math.hypot(i-(e[0]+s*r),t-(e[1]+o*r))}class wu{poly;centre=[0,-6];constructor(t){this.poly=G2(t)}dist(t,e){let n=1/0;const s=this.poly.length;for(let o=0;o<s;o++)n=Math.min(n,O2(t,e,this.poly[o],this.poly[(o+1)%s]));return n}static hump(t,e,n){const s=e<n.zc?n.front:n.back,o=1-(t/n.a)**2-((e-n.zc)/s)**2;return o>0?n.h*Math.pow(o,.55):0}thickness(t,e,n,s,o){const a=Math.min(1,this.dist(t,e)/s);return n*(1-(1-a)*(1-a))+wu.hump(t,e,o)}rayMax(t,e){const[n,s]=this.centre;let o=60;const a=this.poly.length;for(let r=0;r<a;r++){const c=this.poly[r],l=this.poly[(r+1)%a],u=l[0]-c[0],d=l[1]-c[1],f=t*d-e*u;if(Math.abs(f)<1e-9)continue;const h=((c[0]-n)*d-(c[1]-s)*u)/f,p=((c[0]-n)*e-(c[1]-s)*t)/f;h>0&&p>=0&&p<=1&&(o=Math.min(o,h))}return o}contour(t,e,n){const[s,o]=this.centre;if(n(s,o)<t)return null;const a=[];for(let r=0;r<e;r++){const c=(r+.5)/e*Math.PI*2,l=Math.sin(c),u=-Math.cos(c),d=this.rayMax(l,u);let f=0,h=d;if(n(s+l*h,o+u*h)>=t)f=h;else for(let p=0;p<22;p++){const _=(f+h)*.5;n(s+l*_,o+u*_)>=t?f=_:h=_}a.push([s+l*f,o+u*f])}return a}}function z2(i,t,e,n){const s=n?.throttle??.55,o=n?.boosting?1.5:1,a=1+Math.sin(e*15)*.05,r=t*(.75+s*.5)*o*a;for(const c of i){const l=c.material;l instanceof Pn&&(l.emissiveIntensity=r)}}function H2(i){i.updateMatrixWorld(!0);const t=new Nt().copy(i.matrixWorld).invert(),e=new D;let n=0;return i.traverse(s=>{const o=s;if(!o.isMesh)return;const a=o.geometry.attributes.position,r=new Nt().multiplyMatrices(t,o.matrixWorld);for(let c=0;c<a.count;c++)e.fromBufferAttribute(a,c).applyMatrix4(r),n=Math.max(n,e.lengthSq())}),Math.sqrt(n)}function uh(i,t,e,n,s){const o=new D(t[0],t[1]*He,t[2]),a=new D(e[0],e[1]*He,e[2]),r=a.clone().sub(o),c=r.length();if(c<.02)return;r.divideScalar(c);const l=new Re().setFromUnitVectors(new D(0,0,1),r),u=new en().setFromQuaternion(l,"YXZ"),d=o.clone().add(a).multiplyScalar(.5).sub(new D(0,n/2,0).applyQuaternion(l));i.addBrick(d.x,d.y/He,d.z,n,c+n*.5,n/He,{...s,studs:!1,rot:[u.x,u.y,u.z]})}function k2(i){const t=i==="hero",e=new ue({studScale:Ol,detail:i,seed:5151}),n=le("TRANS_LIGHT_BLUE",{emissive:2.5,unique:t}),s=(Q,tt)=>t?Q:tt,o={color:"WHITE",studs:!1},a={color:"LIGHT_BLUISH_GRAY",studs:!1},r={color:"DARK_BLUISH_GRAY",studs:!1},c={color:"MEDIUM_AZURE",studs:!1},l={color:"BRIGHT_LIGHT_ORANGE",studs:!1},u={color:"GUNMETAL",studs:!1},d={color:t?"FLAT_SILVER":"LIGHT_BLUISH_GRAY",studs:!1},f={color:"TRANS_LIGHT_BLUE",studs:!1},h=(Q,tt,$,pt)=>{e.addPolygonPlate(0,tt,0,Q,$,pt)},p=Q=>Q.map(([tt,$])=>[-tt,$]),_=new wu(t?26:14),m=t?72:26,g={a:10.5,front:21,back:22,zc:-6,h:10},S={a:8,front:17,back:12,zc:-6,h:6},x=(Q,tt)=>_.thickness(Q,tt,3,10,g),M=(Q,tt)=>_.thickness(Q,tt,2,8,S),I=[];for(let Q=1;Q<4;Q++)I.push([Q,1]);for(let Q=4;Q<17;Q+=t?1:2)I.push([Q,t?1:2]);const P=(Q,tt)=>Q-1+tt*.5,U=(Q,tt)=>{const $=x(Q,tt);let pt=1;for(const[ut,ht]of I)$>=P(ut,ht)&&(pt=ut+ht);return pt},w=t?1:2,T=(Q,tt)=>{const $=M(Q,tt)/w;return $<.5?-1:-1-w*(Math.floor($-.5)+1)};h(_.poly,-1,2,a);for(const[Q,tt]of I){const $=_.contour(P(Q,tt),m,x);if(!$)break;h($,Q,tt,{color:Q===4?"MEDIUM_AZURE":Q===3?"LIGHT_BLUISH_GRAY":"WHITE",studs:!1})}for(let Q=0;;Q++){const tt=(Q+.5)*w,$=_.contour(tt,m,M);if(!$)break;const pt=-1-Q*w,ut=tt<2.6?"WHITE":"LIGHT_BLUISH_GRAY";h($,pt-w,w,{color:ut,studs:!1})}{const tt=ht=>{const Tt=Ja(Math.abs(ht[0]));return[ht[0]-Math.sign(ht[0]||1)*Tt[0]*.07*(ht[0]===0?0:1),ht[1]-Tt[1]*.07]},$=ra*Math.pow((-28.2-aa)/(Cu-aa),1/Rc),pt=_.poly.filter(([ht,Tt])=>Tt<-28.2&&ht>=0).map(tt),ut=_.poly.filter(([ht,Tt])=>Tt<-28.2&&ht<0).map(tt);h([...pt,[$+.07,-28.2],[-$-.07,-28.2],...ut],-1.08,2.16,l)}const A=t?[9.5,14,18.5,23,27,30.6]:[9.5,18.5,27,30.6],b=3;for(let Q=0;Q<A.length-1;Q++){const tt=A[Q]+.15,$=A[Q+1]-.15,pt=Ja(tt),ut=Ja($),ht=3.3,Tt=Q===A.length-2?4.6:5.5,K=[[tt+pt[0]*ht,Zo(tt)+pt[1]*ht],[$+ut[0]*ht,Zo($)+ut[1]*ht],[$+ut[0]*Tt,Zo($)+ut[1]*Tt],[tt+pt[0]*Tt,Zo(tt)+pt[1]*Tt]];h(K,b,.5,c),h(p(K),b,.5,c)}{const tt=Ja(31.2),$=[-7/Math.hypot(7,2.2),2.2/Math.hypot(7,2.2)],pt=[[31.2+tt[0]*.25,Zo(31.2)+tt[1]*.25],[33.6,2],[34+$[0]*4.6,2+$[1]*4.6-.25]];h(pt,1,1.6,l),h(p(pt),1,1.6,l)}const E=-4.4,y=-19.6;for(const Q of[-1,1])e.addTurbineIntake(Q*2.4,E,y,.62,.6,3.2,{outerColor:"DARK_BLUISH_GRAY",boreColor:"BLACK",vaneColor:"GUNMETAL",vanes:0,segments:s(12,8)});const v=-13,C=2.6,G=U(0,v),N=G+.5;e.addCylinder(0,G-1,v,C+.3,C+.2,1.5,{...o,segments:s(24,12)}),e.addDome(0,N,v,C,2.2,{...f,segments:s(24,12),rings:s(8,4)});const R=t?6:3;for(let Q=0;Q<R;Q++){const tt=Q/R*Math.PI,$=(Q+1)/R*Math.PI,pt=C+.05,ut=2.2+.05;uh(e,[0,N+Math.sin(tt)*ut/He,v-Math.cos(tt)*pt],[0,N+Math.sin($)*ut/He,v-Math.cos($)*pt],.26,o),t&&uh(e,[-Math.cos(tt)*pt,N+Math.sin(tt)*ut/He,v+.6],[-Math.cos($)*pt,N+Math.sin($)*ut/He,v+.6],.22,o)}t&&(e.addBrick(0,N,v+.9,1.4,.7,4,r),e.addDome(0,N+1.6,v+.1,.62,.64,{...o,fullSphere:!0,segments:10,rings:4}),e.addBrick(0,N,v-1.4,2.4,.8,1.6,{color:"BLACK",studs:!1}));const L=-1.5,F=U(0,L);e.addCylinder(0,F-.6,L,2.6,2.4,1.8,{...a,segments:s(20,10)}),e.addBrick(0,-3,13.6,12.4,6,8,r),t&&(e.addGrille(-3.6,5,14.6,3.6,2.4,{color:"LIGHT_BLUISH_GRAY"}),e.addGrille(3.6,5,14.6,3.6,2.4,{color:"LIGHT_BLUISH_GRAY"}));const Y=[-4.2,0,4.2];for(const Q of Y)e.addCylinder(Q,1.5,16.6,1.95,1.95,1.2/He,{...a,rot:[-Ni,0,0],segments:s(18,10)}),e.addEngineNozzle(Q,1.5,16.4,1.72,1.5,8,{outerColor:"DARK_BLUISH_GRAY",coreColor:"TRANS_LIGHT_BLUE",coreMaterialOverride:n,coreMaterialKey:"marlin_engine",coreEmissive:2.5,ribs:2,segments:s(18,10)});const H=9,k=1.5,z=1.15,q=[0,0,Ni];for(const Q of[-1,1]){const tt=Q*H;e.addCylinder(tt,k,29,z,z,23/He,{...o,rot:[-Ni,0,0],segments:s(16,8)}),e.addCylinder(tt,k,6,z,.6,2/He,{...o,rot:[-Ni,0,0],segments:s(16,8)}),e.addCylinder(tt,k,18,z+.06,z+.06,.6/He,{...c,rot:[-Ni,0,0],segments:s(16,8)}),e.addCylinder(tt,k,29,z,.7,1.4/He,{...r,rot:[Ni,0,0],segments:s(16,8)});const $=10.5,pt=St=>21+St*(5.8/$),ut=St=>29.6-St*(.6/$),ht=2,Tt=k+z/He-.5,K=(St,Ot,yt,Zt)=>{e.addPolygonPlate(tt+yt*He/2,Ot,0,St,yt,{...Zt,rot:q})};K([[0,pt(0)+1.2],[$,pt($)+1],[$,ut($)],[0,ut(0)]],Tt,ht,o),K([[0,pt(0)],[$,pt($)],[$,pt($)+1],[0,pt(0)+1.2]],Tt,ht,c);const st=8.8;K([[0,pt(st)+.05],[$-st,pt($)+.05],[$-st,ut($)-.05],[0,ut(st)-.05]],Tt+st/He,ht+.3,l),t&&K([[.6,pt(.6)+2.2],[4.2,pt(4.2)+2],[4.2,ut(4.2)-.6],[.6,ut(.6)-.6]],Tt,ht+.3,a),K([[0,23.6],[-2.8,26.6],[-2.8,28.6],[0,29.3]],k-z/He+.5,ht,o)}h([[-H-1.6,26.6],[H+1.6,26.6],[H+1.6,29],[-H-1.6,29]],k-1,2,o),h([[-H+1.4,26.9],[H-1.4,26.9],[H-1.4,28],[-H+1.4,28]],k+1,.5,c);const J=17,j=1.5,rt=T(J,-3),ft=Math.min(rt-2.6,-6),vt=ft-j/He,dt=[];for(const Q of[-1,1]){const tt=Q*J;e.addBrick(tt,ft-.3,-3,1.2,6.4,rt-ft+.6,r);const $=(pt,ut,ht,Tt,K,st=!0)=>{e.addCylinder(tt,vt,pt,ut,ht,Tt/He,{...K,rot:[st?-Ni:Ni,0,0],segments:s(18,10)})};$(5,j,j,14,o),$(-9,j,.7,2,r),$(5,j-.05,.8,1.6,a,!1),$(-6.6,j+.07,j+.07,.8,l),$(1.2,j+.06,j+.06,.5,a),$(3.4,j+.06,j+.06,.5,a),$(-10.6,.5,.5,6.4,u),$(-10.6,.68,.62,1.6,r),$(-16,.78,.78,1.6,r),$(-17.6,.6,.6,.5,d),dt.push(e.toLocalPos(tt,vt,-18.2))}if(t){const Q=($,pt,ut,ht)=>{const Tt=U($,pt);for(const[K,st]of[[-1,-1],[1,-1],[-1,1],[1,1]])if(U($+K*ut/2,pt+st*ht/2)!==Tt)return null;return Tt},tt=[[13.5,-9,2,4,"studs","LIGHT_BLUISH_GRAY"],[16.5,-4.8,3,2,"tile","WHITE"],[21,-6,2,3,"grille","DARK_BLUISH_GRAY"],[24.2,-2,2,2,"studs","WHITE"],[18.8,-.4,4,1,"tile","DARK_BLUISH_GRAY"],[17,-12,3,1,"tile","WHITE"],[12.6,-2.8,1,3,"grille","DARK_BLUISH_GRAY"],[22.4,1.6,2,2,"tile","WHITE"],[15,3.6,2,2,"grille","DARK_BLUISH_GRAY"],[19.6,3.4,2,1,"studs","DARK_BLUISH_GRAY"],[11.8,4.8,2,2,"studs","LIGHT_BLUISH_GRAY"]];for(const $ of[-1,1]){for(const[pt,ut,ht,Tt,K,st]of tt){const St=Q($*pt,ut,ht,Tt);St!==null&&(K==="studs"?e.addPlate($*pt,St,ut,ht,Tt,{color:st}):K==="grille"?e.addGrille($*pt,St,ut,ht,Tt,{color:st}):e.addTile($*pt,St,ut,ht,Tt,{color:st,studs:!1},.6))}e.addGrille($*3.6,U($*3.6,1),1,1.4,2,{color:"DARK_BLUISH_GRAY"})}}const lt=e.build("BrickMarlin"),gt=lt.group,V=e.getPartBoxes(),Ct=[...lt.engineMeshes],_t=new ue({studScale:Ol,detail:i,seed:5152});_t.addCylinder(0,0,0,2.5,2.4,1.5,{...r,segments:s(22,10)}),_t.addBrick(0,1.5,.6,4.2,3.6,3.5,o),_t.addCurvedSlope(0,1.5,-1.9,4.2,1.4,3.5,o),_t.addSlope(0,5,1.6,3,1.6,1.5,{...a,matte:!1}),_t.addTile(0,5,-.3,3,2.2,l),t&&(_t.addBrick(0,5,2.6,1.2,.8,2,r),_t.addSingleStud(0,7,2.6,{color:"LIGHT_BLUISH_GRAY"}));for(const Q of[-1,1])_t.addCylinder(Q*1,3.2,-1.8,.55,.5,1.8/He,{...r,rot:[-Ni,0,0],segments:s(12,8)}),_t.addCylinder(Q*1,3.2,-2.8,.3,.3,5/He,{...u,rot:[-Ni,0,0],segments:s(10,6)}),_t.addCylinder(Q*1,3.2,-7,.4,.4,.8/He,{...r,rot:[-Ni,0,0],segments:s(10,6)});const Mt=_t.build("BrickMarlinTurret"),xt=new Xe;xt.name="MarlinTurret",xt.position.copy(e.toLocalPos(0,F+1.2,L)),xt.add(Mt.group),gt.add(xt),xt.updateMatrix(),V.push(..._t.getPartBoxes(xt.matrix));const Gt=new Xe;Gt.name="Marlin",Gt.add(gt);const Rt=wi(V,.28*Ol);Gt.userData.brickConnectivity=Rt,Rt.connected||console.warn(`[marlin] ${Rt.detachedCount} detached part(s) across ${Rt.componentCount} components`);const W=[-1,1].map(Q=>e.toLocalPos(Q*2.4,E,y-1.4)),B=H2(Gt)*1.02;let nt=0;return{id:"marlin",root:Gt,muzzles:dt,torpedoMuzzles:W,engineMeshes:Ct,cockpitOffset:e.toLocalPos(0,N+2.6,v),boundingRadius:B,brickColors:["WHITE","LIGHT_BLUISH_GRAY","MEDIUM_AZURE","DARK_BLUISH_GRAY","BRIGHT_LIGHT_ORANGE"].map(Le),updateAnimation:(Q,tt,$)=>{const pt=Math.sin(tt*.4)*.75;nt+=(pt-nt)*Math.min(1,Q*3),xt.rotation.y=nt,z2(Ct,2.5,tt,$)},dispose:()=>{Gt.traverse(Q=>{Q instanceof ve&&Q.geometry.dispose()}),t&&n.dispose()}}}const Qe=.25,Ne=.4,dh=new Nt,tc=new en;function an(i){return new D(i[0],i[1],i[2])}function Gc(i,t,e){return dh.makeBasis(i,t,e),tc.setFromRotationMatrix(dh,"YXZ"),[tc.x,tc.y,tc.z]}function Be(i,t,e,n,s,o,a,r){const c=Math.min(n,s);i.addBrick((t+e)*.5,c/Ne,(o+a)*.5,Math.abs(e-t),Math.abs(a-o),Math.abs(s-n)/Ne,{studs:!1,...r})}function Fn(i,t,e,n,s){const o=t.map(an),a=new D;for(const f of o)a.add(f);a.divideScalar(o.length);const r=new D;for(let f=0;f<o.length;f++){const h=o[f],p=o[(f+1)%o.length];r.x+=(h.y-p.y)*(h.z+p.z),r.y+=(h.z-p.z)*(h.x+p.x),r.z+=(h.x-p.x)*(h.y+p.y)}r.normalize(),r.dot(an(n))<0&&r.negate();const c=new D().subVectors(o[1],o[0]);c.addScaledVector(r,-c.dot(r)).normalize();const l=new D().crossVectors(c,r),u=o.map(f=>{const h=f.clone().sub(a);return[h.dot(c),h.dot(l)]}),d=a.clone().addScaledVector(r,-e);i.addPolygonPlate(d.x,d.y/Ne,d.z,u,e/Ne,{...s,rot:Gc(c,r,l)})}function Gr(i,t,e,n,s,o,a){const r=an(t),c=an(e),l=new D().subVectors(c,r),u=l.length();l.normalize();const d=an(o);d.addScaledVector(l,-d.dot(l)).normalize();const f=new D().crossVectors(d,l),h=r.clone().add(c).multiplyScalar(.5).addScaledVector(d,-s*.5);i.addBrick(h.x,h.y/Ne,h.z,n,u,s/Ne,{studs:!1,...a,rot:Gc(f,d,l)})}function us(i,t,e,n,s,o){const a=an(t),r=an(e),c=new D().subVectors(r,a),l=c.length();c.normalize();const u=Math.abs(c.y)<.9?new D(0,1,0):new D(1,0,0),d=new D().crossVectors(u,c).normalize(),f=new D().crossVectors(d,c);i.addCylinder(a.x,a.y/Ne,a.z,n,s,l/Ne,{studs:!1,...o,rot:Gc(d,c,f)})}function Or(i,t,e){return[i[0]+(t[0]-i[0])*e,i[1]+(t[1]-i[1])*e,i[2]+(t[2]-i[2])*e]}function V2(i){i.updateMatrixWorld(!0);const t=new cn().setFromObject(i);if(t.isEmpty())return 7;const e=t.getBoundingSphere(new Ci);return Number((e.radius+e.center.length()).toFixed(2))}const W2=[[-12,-22],[12,-22],[25,-9],[25,8],[14,21],[-14,21],[-25,8],[-25,-9]],Y2=[-.9,-.9,-.3,.4,1,1,.4,-.3],hh={k:1,y:-1.4,dz:0,droop:!0},ec={k:1,y:.2,dz:0,droop:!0},Us={k:.9,y:1.8,dz:0},qi={k:.66,y:6.6,dz:2},on={k:.36,kx:.3,kz:.52,y:10,dz:4.2},fh={k:.76,y:-1.4,dz:0},zl={k:.6,y:-4.4,dz:0},En=(i,t)=>{const[e,n]=W2[t%8];return[e*(i.kx??i.k),i.y+(i.droop?Y2[t%8]:0),n*(i.kz??i.k)+i.dz]},ph=-26.2,K2=[-10.2,-3.4,3.4,10.2],X2=-2.8,Ho=17.2,$i=2.3,An=-6.25,vi=1.15,nc=[-4.6,5.4],ic=4;function q2(i){const t=i==="hero",e=new ue({studScale:Qe,detail:i,seed:7201}),n=le("TRANS_ORANGE",{emissive:2.7,unique:!0}),s=le("TRANS_ORANGE",{emissive:1.7,unique:!0}),o=[n,s],a={color:"BLACK",studs:!1},r={color:"GUNMETAL",studs:!1},c={color:"DARK_RED",studs:!1},l={color:"DARK_BLUISH_GRAY",studs:!1},u={color:"DARK_ORANGE",studs:!1},d={color:"TRANS_ORANGE",materialOverride:s,materialKey:"breaker_ember",studs:!1},f=t?14:8,h=(b,E,y,v,C,G=.6)=>{const N=En(b,y),R=En(b,y+1),L=En(E,y+1),F=En(E,y),Y=(N[0]+R[0])*.5,H=(N[2]+R[2])*.5,k=[Y,G*30,H],z=an(N),q=new D().subVectors(an(R),z).cross(new D().subVectors(an(L),z)).normalize();Math.abs(q.dot(new D().subVectors(an(F),z)))>.04?(Fn(e,[N,R,L],v,k,C),Fn(e,[N,L,F],v,k,C)):Fn(e,[N,R,L,F],v,k,C)},p=(b,E,y,v,C,G)=>{const N=an(En(b,y)),R=an(En(b,y+1)),L=an(En(E,y+1)),F=an(En(E,y)),Y=new D().subVectors(R,N).cross(new D().subVectors(F,N)).normalize(),H=N.clone().add(R).multiplyScalar(.5);Y.dot(new D(H.x,15,H.z))<0&&Y.negate();const k=N.distanceTo(R),z=F.distanceTo(L),q=v/k,J=v/z,j=(V,Ct,_t)=>V.clone().lerp(Ct,_t),rt=.16,ft=j(j(N,R,q),j(F,L,J),rt),vt=j(j(R,N,q),j(L,F,J),rt),dt=j(j(R,N,q),j(L,F,J),1-rt),lt=j(j(N,R,q),j(F,L,J),1-rt),gt=[ft,vt,dt,lt].map(V=>[V.x+Y.x*C,V.y+Y.y*C,V.z+Y.z*C]);Fn(e,gt,.4,[Y.x,Y.y,Y.z],G)},_=(b,E,y,v,C)=>{const G=an(En(b,y)),N=an(En(b,y+1)),R=an(En(E,y+1)),L=an(En(E,y)),F=G.clone().lerp(N,v),Y=L.clone().lerp(R,v),H=F.clone().lerp(Y,C),k=new D().subVectors(N,G).normalize(),z=new D().subVectors(Y,F).normalize(),q=new D().crossVectors(z,k).normalize();q.dot(new D(H.x,20,H.z))<0&&q.negate();const J=k.clone().addScaledVector(q,-k.dot(q)).normalize(),j=new D().crossVectors(J,q);return{x:H.x,y:H.y,z:H.z,rot:Gc(J,q,j)}};for(let b=0;b<8;b++){const E=b%2===1;h(hh,ec,b,.8,l,0),h(ec,Us,b,.6,a),h(Us,qi,b,.6,E?l:a),h(qi,on,b,.6,E?a:l),h(fh,hh,b,.6,a,-1),h(zl,fh,b,.6,a,-.6),E||p(Us,qi,b,b===2||b===6?2.2:1.6,.05,c),E?p(qi,on,b,1,.3,c):t&&p(qi,on,b,1.4,.12,a)}if(t){for(let b=0;b<8;b++){const E=b%2===1,y=b===0||b===4?4:3;for(let v=0;v<y;v++){const C=(v+.5)/y,G=_(ec,Us,b,C,.5);e.addPlate(G.x,G.y/Ne,G.z,4,1,{color:v%2===0?"DARK_BLUISH_GRAY":"BLACK",rot:G.rot})}if(E){const v=_(Us,qi,b,.5,.16);e.addPlate(v.x,v.y/Ne,v.z,6,1,{color:"DARK_BLUISH_GRAY",rot:v.rot});const C=_(Us,qi,b,.5,.45);e.addGrille(C.x,C.y/Ne,C.z,4,2,{color:"GUNMETAL",rot:C.rot});const G=_(Us,qi,b,.5,.82);e.addTile(G.x,G.y/Ne,G.z,3,1,{color:"DARK_RED",rot:G.rot})}}for(const b of[.3,.7]){const E=_(qi,on,4,b,.45);e.addGrille(E.x,E.y/Ne,E.z,3,2,{color:"GUNMETAL",rot:E.rot})}}else for(const b of[0,4]){const E=_(ec,Us,b,.5,.5);e.addTile(E.x,E.y/Ne,E.z,12,1,{color:"DARK_BLUISH_GRAY",rot:E.rot})}{const b=[],E=[];for(let C=0;C<8;C++)b.push(En(on,C)),E.push(En(zl,C));Fn(e,b,.8,[0,1,0],l),Fn(e,E,.8,[0,-1,0],a);const y=(C,G,N,R,L,F)=>{const Y=on.y,H=Y+R,k=[],z=[];for(let q=0;q<6;q++){const J=q/6*Math.PI*2+Math.PI/6,j=Math.cos(J),rt=Math.sin(J);k.push([j*G,Y-.2,C+rt*N]),z.push([j*G*.55,H,C+rt*N*.62])}for(let q=0;q<6;q++){const J=(q+1)%6,j=(k[q][0]+k[J][0])*.5,rt=(k[q][2]+k[J][2])*.5-C;Fn(e,[k[q],k[J],z[J],z[q]],.5,[j,2,rt],F)}Fn(e,z,.6,[0,1,0],L)},v=on.dz;y(v-7.5,4.2,3.4,1,l,a),y(v+.5,5.2,4.4,1.5,c,a),y(v+8.2,4.2,3.2,1,l,a),Be(e,-14,14,-1.4,1.8,-12,14,a),Be(e,-6,6,1.8,9.6,-2,11,a)}for(const b of t?[1,2,3,5,6,7]:[1,3,5,7]){const E=En(qi,b),y=En(on,b),v=[E[0],25,E[2]];Gr(e,Or(E,y,.08),Or(y,E,.12),.32,.32,v,d)}if(t){for(const E of[-1,1])e.addPlate(E*5.6,on.y/Ne,on.dz+4.6,2,4,{color:"DARK_BLUISH_GRAY"}),e.addPlate(E*5.6,on.y/Ne,on.dz-4,2,3,{color:"DARK_BLUISH_GRAY"});const b=on.y+1.5;Be(e,-.8,.8,b-.2,b+.6,on.dz-.6,on.dz+1.4,r),us(e,[-.45,b+.5,on.dz+.9],[-.45,b+1,on.dz+1.5],.12,.12,{...r,segments:6}),us(e,[.45,b+.5,on.dz+.9],[.45,b+.8,on.dz+1.3],.12,.12,{...r,segments:6})}const m=-1;{const b=ph,E=y=>y+m;Be(e,-4.2,4.2,E(-4.4),E(-1.4),b+3.2,-13,a),Be(e,-4,4,E(-1.4),-1.3,-18.5,-13,a),Fn(e,[[-4.8,E(-.9),-17],[4.8,E(-.9),-17],[4.3,E(-1.5),b],[-4.3,E(-1.5),b]],.8,[0,1,-.2],c),Fn(e,[[-4.3,E(-1.5),b],[4.3,E(-1.5),b],[4,E(-2.75),b+.45],[-4,E(-2.75),b+.45]],.7,[0,0,-1],l);for(const y of[-1,1])Fn(e,[[y*4.8,E(-.9),-17],[y*4.3,E(-1.5),b],[y*4,E(-2.75),b+.45],[y*4.4,E(-2.9),-17]],.6,[y,0,-.2],r);Be(e,-3.8,3.8,E(-3.55),E(-2.7),b+.8,b+3.4,a),Fn(e,[[-3.3,E(-2.92),b+.62],[3.3,E(-2.92),b+.62],[3.3,E(-3.32),b+.62],[-3.3,E(-3.32),b+.62]],.3,[0,0,-1],d),Fn(e,[[-4,E(-3.5),b+.6],[4,E(-3.5),b+.6],[4.2,E(-4.6),b+3.4],[-4.2,E(-4.6),b+3.4]],.6,[0,-.6,-1],r);for(const y of[-1,1])Fn(e,[[y*4,E(-2.75),b+.45],[y*4,E(-3.5),b+.6],[y*4.2,E(-4.6),b+3.4],[y*4.4,E(-2.9),b+3.4]],.5,[y,0,-.3],a);if(t){Gr(e,[0,E(-.85),-17.2],[0,E(-1.45),b+.2],.7,.3,[0,1,-.1],r);for(const y of[-1,1])e.addSingleStud(y*2.6,E(-1.25)/Ne,b+1.6,{color:"GUNMETAL",rot:[-.1,0,0]})}}const g=-3+m;for(const b of[-1,1]){const E=b*6;Be(e,E-.9,E+.9,g-1.6,-1.4,-20.5,-10,r),e.addTaperedWedge(E,(g-1.6)/Ne,-21.6,1.8,1.1,3.2/Ne,1.4/Ne,2.2,{color:"DARK_BLUISH_GRAY",yFrontOffsetPlates:1/Ne}),Be(e,b*4.2,b*5.2,g-1.2,-1.6,-19.5,-14,a),us(e,[E,g,-22],[E,g,-28.6],.36,.36,{...r,segments:t?10:6}),us(e,[E,g,-29],[E,g,-27.5],.52,.52,{...l,segments:t?10:6}),t&&(us(e,[E,g,-25],[E,g,-24.4],.5,.5,{...u,segments:10}),Be(e,E-.95,E+.95,g-.4,g+.4,-19.5,-11,l))}Be(e,-13.6,13.6,-4.4,-1.4,11.5,Ho+.2,a),Be(e,-13.8,13.8,-1.9,-1.3,12,Ho+.6,r),Be(e,-13.8,13.8,-4.5,-3.9,12,Ho+.6,r);for(const b of K2)e.addEngineNozzle(b,X2/Ne,Ho,1.5,1.32,3/Ne,{outerColor:"GUNMETAL",coreColor:"TRANS_ORANGE",coreMaterialOverride:n,coreMaterialKey:"breaker_engine",coreEmissive:2.7,ribs:2,segments:f});for(const b of[-13.6,-6.8,0,6.8,13.6])Be(e,b-.35,b+.35,-4.2,-1.5,Ho,Ho+2.2,l);for(const b of[-1,1]){const E=[b*16.5,-2.6,-4.5],y=[b*16.5,-2.6,5.5],v=[b*26.4,-8.6,4.2],C=[b*26.4,-8.6,-.4];Fn(e,[E,y,v,C],.8,[b*.5,1,0],c),Gr(e,Or(E,C,.05),C,.9,.7,[0,0,-1],l),Gr(e,[C[0],C[1],C[2]-.2],[v[0],v[1],v[2]+.2],.9,.7,[b,-.6,0],l),Be(e,b*14.5,b*17.2,-3.4,-1.4,-5,6,r),t&&Gr(e,Or(E,y,.5),Or(C,v,.5),.95,.25,[0,0,1],u)}const S=-5.3,x=zl.y;for(const b of[-1,1])if(Be(e,b*4.2,b*5,S,x+.2,-9.5,10.5,r),t)for(let E=-9;E<10;E+=1){const y=Math.round(E)%2===0?u:a;Be(e,b*5,b*5.22,S+.15,x-.1,E+.04,E+.96,y)}else Be(e,b*5,b*5.18,S+.15,x-.1,-9,10,u);for(const b of[-9.5,.5,10.5])Be(e,-5,5,S+.1,x,b-.4,b+.4,r);for(const b of[-1,1])for(const E of nc){const y=b*$i,v=E-ic,C=E+ic;us(e,[y,An,C],[y,An,v+1.2],vi,vi,{...c,segments:t?12:8}),us(e,[y,An,v+1.2],[y,An,v-.4],vi,.4,{...r,segments:t?12:8}),us(e,[y,An,v+2.4],[y,An,v+1.6],vi+.06,vi+.06,{...u,segments:t?12:8}),t&&(us(e,[y,An,C-1],[y,An,C-1.6],vi+.06,vi+.06,{...u,segments:12}),Be(e,y-.12,y+.12,An-vi-.5,An+vi+.5,C-1.2,C+.2,r),Be(e,y-vi-.5,y+vi+.5,An-.12,An+.12,C-1.2,C+.2,r))}const M=[],I=[],P=[],U=(b,E,y,v)=>{for(const C of nc)for(const G of[-2.4,2.4]){const N=C+G;Be(b,v*$i-.6-E,v*$i+.6-E,An+vi-.35-y,S+.3-y,N-.45,N+.45,r),Be(b,v*$i+v*.5-E,v*$i+v*1.45-E,An-.2-y,S+.3-y,N-.35,N+.35,r),t&&Be(b,v*$i-.62-E,v*$i+.62-E,S-.3-y,S-.05-y,N-.47,N+.47,u)}};for(const b of[-1,1])if(t){const E=b*($i+1),y=S+.2,v=new ue({studScale:Qe,detail:i,seed:7250+b});U(v,E,y,b);const C=v.build(`BreakerClamps_${b>0?"R":"L"}`),G=new Xe;G.position.set(E*Qe,y*Qe,0),G.add(C.group),G.updateMatrix(),I.push(...v.getPartBoxes(G.matrix)),M.push(G),P.push(C.group)}else U(e,0,0,b);const w=e.build("BrickBreaker");for(const b of M)w.group.add(b);const T=wi([...e.getPartBoxes(),...I],.28*Qe);T.connected||console.warn(`[Breaker:${i}] ${T.detachedCount} detached parts in ${T.componentCount} components`,T.detachedBoxes.slice(0,6).map(b=>{const E=b.getCenter(new D).divideScalar(Qe);return`(${E.x.toFixed(1)},${E.y.toFixed(1)},${E.z.toFixed(1)})`}).join(" "));const A=1.7;return{id:"breaker",root:w.group,muzzles:[new D(-6*Qe,g*Qe,-29.1*Qe),new D(6*Qe,g*Qe,-29.1*Qe)],torpedoMuzzles:[new D(-$i*Qe,An*Qe,(nc[0]-ic-.5)*Qe),new D($i*Qe,An*Qe,(nc[0]-ic-.5)*Qe)],engineMeshes:w.engineMeshes,cockpitOffset:new D(0,(-2.6+m)*Qe,(ph+3)*Qe),boundingRadius:V2(w.group),brickColors:["DARK_BLUISH_GRAY","BLACK","DARK_RED","GUNMETAL","DARK_ORANGE"].map(Le),updateAnimation:(b,E,y)=>{const v=y?.throttle??.55,C=y?.boosting?1.7:1,G=1+Math.sin(E*9)*.06+Math.max(0,Math.sin(E*1.3))**6*.18,N=2.7*(.62+v*.75)*C*G;for(const R of w.engineMeshes){const L=R.material;L instanceof Pn&&(L.emissiveIntensity=N)}s.emissiveIntensity=A*(.85+.15*Math.sin(E*2.1)),M.forEach((R,L)=>{const F=Math.max(0,Math.sin(E*2.7+L*1.9))**12;R.rotation.z=(L===0?-1:1)*F*.07*Math.sin(E*41+L)})},dispose:()=>{w.group.traverse(b=>{b instanceof ve&&b.geometry.dispose()});for(const b of P)b.clear();for(const b of o)b.dispose()}}}const Ve=.25,Ke=.4,mh=new Nt,sc=new en;function fo(i){return new D(i[0],i[1],i[2])}function Lu(i,t,e){return mh.makeBasis(i,t,e),sc.setFromRotationMatrix(mh,"YXZ"),[sc.x,sc.y,sc.z]}function pn(i,t,e,n,s,o,a,r){const c=Math.min(n,s);i.addBrick((t+e)*.5,c/Ke,(o+a)*.5,Math.abs(e-t),Math.abs(a-o),Math.abs(s-n)/Ke,{studs:!1,...r})}function Mn(i,t,e,n,s){const o=t.map(fo),a=new D;for(const f of o)a.add(f);a.divideScalar(o.length);const r=new D;for(let f=0;f<o.length;f++){const h=o[f],p=o[(f+1)%o.length];r.x+=(h.y-p.y)*(h.z+p.z),r.y+=(h.z-p.z)*(h.x+p.x),r.z+=(h.x-p.x)*(h.y+p.y)}r.normalize(),r.dot(fo(n))<0&&r.negate();const c=new D().subVectors(o[1],o[0]);c.addScaledVector(r,-c.dot(r)).normalize();const l=new D().crossVectors(c,r),u=o.map(f=>{const h=f.clone().sub(a);return[h.dot(c),h.dot(l)]}),d=a.clone().addScaledVector(r,-e);i.addPolygonPlate(d.x,d.y/Ke,d.z,u,e/Ke,{...s,rot:Lu(c,r,l)})}function zr(i,t,e,n,s,o,a){const r=fo(t),c=fo(e),l=new D().subVectors(c,r),u=l.length();l.normalize();const d=fo(o);d.addScaledVector(l,-d.dot(l)).normalize();const f=new D().crossVectors(d,l),h=r.clone().add(c).multiplyScalar(.5).addScaledVector(d,-s*.5);i.addBrick(h.x,h.y/Ke,h.z,n,u,s/Ke,{studs:!1,...a,rot:Lu(f,d,l)})}function Rn(i,t,e,n,s,o){const a=fo(t),r=fo(e),c=new D().subVectors(r,a),l=c.length();c.normalize();const u=Math.abs(c.y)<.9?new D(0,1,0):new D(1,0,0),d=new D().crossVectors(u,c).normalize(),f=new D().crossVectors(d,c);i.addCylinder(a.x,a.y/Ke,a.z,n,s,l/Ke,{studs:!1,...o,rot:Lu(d,c,f)})}function Bs(i,t,e){return[i[0]+(t[0]-i[0])*e,i[1]+(t[1]-i[1])*e,i[2]+(t[2]-i[2])*e]}function $2(i,t,e,n){const s=n?.throttle??.55,o=n?.boosting?1.55:1,a=1+Math.sin(e*18)*.05,r=t*(.76+s*.52)*o*a;for(const c of i){const l=c.material;l instanceof Pn&&(l.emissiveIntensity=r)}}function Z2(i){i.updateMatrixWorld(!0);const t=new cn().setFromObject(i);if(t.isEmpty())return 7;const e=t.getBoundingSphere(new Ci);return Number((e.radius+e.center.length()).toFixed(2))}const Hl=[[1.2,2.5],[3,1.2],[3,-1.2],[1.2,-2.5],[-1.2,-2.5],[-3,-1.2],[-3,1.2],[-1.2,2.5]],bn=-12,ds=19,gh=-26,xi=[[1.3,2.2],[2.6,.9],[2.6,-.9],[1.3,-2.2],[-1.3,-2.2],[-2.6,-.9],[-2.6,.9],[-1.3,2.2]],Q2=6,ii=-3,Zi=18,kl=-6.8,or=2.5,cu=7.5,gs=12.5,bc=17.6,je=18.5,Ef=-7,Af=4.5,Cc=(Af-Ef)/(bc-or),_h=Math.sqrt(1+Cc*Cc),ko=[[or,16.5],[cu,10.6],[gs,10],[bc,13.2]],co=i=>Ef+(i-or)*Cc;function lo(i){for(let t=0;t<ko.length-1;t++){const[e,n]=ko[t],[s,o]=ko[t+1];if(i<=s||t===ko.length-2)return n+(i-e)/(s-e)*(o-n)}return ko[ko.length-1][1]}const Hr=i=>co(i)+.3*(lo(i)-co(i)),Vl=i=>lo(i)-1.5,Wl=.2,si=1.05,Yl=.55,Vo=.5,Qt=(i,t,e,n)=>[t,i.sy*e-i.oy,n],Wo=(i,t,e,n)=>[t,i.sy*e,n];function j2(i){const t=i==="hero",e=new ue({studScale:Ve,detail:i,seed:7101}),n=le("TRANS_ORANGE",{emissive:2.6,unique:!0}),s=le("TRANS_PINK",{emissive:1.9,unique:!0}),o=[n,s],a={color:"BLACK",studs:!1},r={color:"GUNMETAL",studs:!1},c={color:"DARK_RED",studs:!1},l={color:"DARK_BLUISH_GRAY",studs:!1},u={color:"MAGENTA",studs:!1},d={color:"TRANS_PINK",materialOverride:s,materialKey:"revenant_glow",studs:!1},f=t?14:8;pn(e,-3,3,-1.2,1.2,bn,ds,a),pn(e,-1.2,1.2,1.2,2.5,bn,ds,a),pn(e,-1.2,1.2,-2.5,-1.2,bn,ds,a);const h=t?[[bn,-6.1],[-5.9,3.9],[4.1,11.9],[12.1,ds]]:[[bn,ds]];for(const E of[-1,1])for(const y of[-1,1]){const v=[E*1.2,y*2.5,0],C=[E*3,y*1.2,0];h.forEach(([G,N],R)=>{const L=y>0?R%2===0?r:c:R===1?c:r;Mn(e,[[v[0],v[1],G],[C[0],C[1],G],[C[0],C[1],N],[v[0],v[1],N]],.4,[E,y,0],t?L:y>0?c:r)})}const p=[0,.55,gh],_=[0,-.55,gh],m=.55,g=(E,y)=>[Hl[E][0],Hl[E][1],y],S=E=>Hl[E][1]>0?p:_,x=[c,r,c,a,c,r,c,a];for(let E=0;E<8;E++){const y=(E+1)%8,v=g(E,bn),C=g(y,bn),G=S(E),N=S(y),R=Bs(v,G,m),L=Bs(C,N,m),F=[(v[0]+C[0])*.5,(v[1]+C[1])*.5,0],Y=[F[0],F[1],-1.5];Mn(e,[v,C,L,R],.4,Y,x[E]),Mn(e,G===N?[R,L,G]:[R,L,N,G],.4,Y,E%2===1?l:r)}pn(e,-1.2,1.2,-1,1,bn-6,bn,a);{for(const v of[6,7,0]){const C=(v+1)%8,G=g(v,bn),N=g(C,bn),R=S(v),L=S(C),F=[(G[0]+N[0])*.5,(G[1]+N[1])*.5,0],Y=H=>[H[0]+F[0]*.05,H[1]+F[1]*.05,H[2]];Mn(e,[Y(Bs(G,R,.05)),Y(Bs(N,L,.05)),Y(Bs(N,L,.12)),Y(Bs(G,R,.12))],.35,[F[0],F[1],-1],d)}Mn(e,[[-1.25,2.62,bn+.2],[1.25,2.62,bn+.2],[1.25,2.62,bn+1.6],[-1.25,2.62,bn+1.6]],.3,[0,1,0],u)}{const E=ds+2.5,y=.62;for(let v=0;v<8;v++){const C=(v+1)%8,G=g(v,ds),N=g(C,ds),R=[G[0]*y,G[1]*y,E],L=[N[0]*y,N[1]*y,E],F=[(G[0]+N[0])*.5,(G[1]+N[1])*.5,.8];Mn(e,[G,N,L,R],.4,F,r)}pn(e,-1.6,1.6,-1.4,1.4,ds,E,a),e.addEngineNozzle(0,0,E-.2,1.7,1.45,4.4/Ke,{outerColor:"GUNMETAL",coreColor:"TRANS_ORANGE",coreMaterialOverride:n,coreMaterialKey:"revenant_engine",coreEmissive:2.6,ribs:2,segments:f})}for(const E of[-1,1])pn(e,E*2.95,E*3.2,-1,1,bn+.4,ii,l),t&&e.addGrille(E*3.2,0,-7.2,1.6,3.2,{color:"GUNMETAL",rot:[0,0,-E*Math.PI*.5]}),Rn(e,[E*2.15,0,-15.2],[E*2.15,0,-11.2],.55,.55,{...r,segments:t?12:8}),Rn(e,[E*2.15,0,-15.3],[E*2.15,0,-15.15],.4,.4,{...a,segments:t?12:8}),t&&Rn(e,[E*2.15,0,-14.6],[E*2.15,0,-14.1],.66,.66,{...u,segments:12});for(const E of[-1,1]){const y=E*2.1;pn(e,y-.7,y+.7,-3.4,-1.6,-13,-5,r),e.addTaperedWedge(y,-3.4/Ke,-14.5,1.4,.8,1.8/Ke,1/Ke,3,{color:"GUNMETAL",yFrontOffsetPlates:.3/Ke}),Rn(e,[y,-2.75,-15.5],[y,-2.75,-27.2],.3,.3,{...r,segments:t?10:6}),Rn(e,[y,-2.75,-27.4],[y,-2.75,-25.8],.46,.46,{...l,segments:t?10:6}),t&&(Rn(e,[y,-2.75,-18],[y,-2.75,-17.2],.42,.42,{...u,segments:10}),pn(e,y-.72,y+.72,-3,-2.4,-12,-6,l))}for(const E of[-1,1]){const y=E*Q2,v=(L,F)=>[y+xi[L][0],xi[L][1],F];pn(e,y-2.6,y+2.6,-.9,.9,ii,Zi,a),pn(e,y-1.3,y+1.3,.9,2.2,ii,Zi,a),pn(e,y-1.3,y+1.3,-2.2,-.9,ii,Zi,a),pn(e,E*2.9,E*3.5,-.9,.9,ii+1,Zi-1,r);const C=t?[[ii,6.9],[7.1,Zi]]:[[ii,Zi]];for(let L=0;L<8;L++){const F=(L+1)%8;if(!(L===0||L===2||L===4||L===6))continue;const H=(xi[L][0]+xi[F][0])*.5,k=(xi[L][1]+xi[F][1])*.5,z=H*E>0||E*H>0;C.forEach(([q,J],j)=>{const rt=k>0,ft=rt&&E*H>0?j===0?c:r:rt?r:j===1?c:r;Mn(e,[v(L,q),v(F,q),v(F,J),v(L,J)],.4,[H,k,0],z?ft:r)})}const G=[y+E*1.1,.5,kl],N=[y+E*1.1,-.5,kl];for(let L=0;L<8;L++){const F=(L+1)%8,Y=v(L,ii),H=v(F,ii),k=xi[L][1]>0?G:N,z=xi[F][1]>0?G:N,q=[(xi[L][0]+xi[F][0])*.5,(xi[L][1]+xi[F][1])*.5,-1.2],J=L===0||L===4?l:L===1||L===2||L===3?E>0?r:c:E>0?c:r;Mn(e,k===z?[Y,H,k]:[Y,H,z,k],.4,q,J)}pn(e,y-1+E*.4,y+1+E*.4,-.7,.7,kl+2.2,ii,a);const R=y+E*2.6;pn(e,R,R+E*.22,.25,.85,ii+.5,Zi-.5,l),pn(e,R,R+E*.22,-.85,-.25,ii+.5,Zi-.5,l),pn(e,R,R+E*.14,-.15,.15,ii+1.5,Zi-2,d),t?(e.addPlate(y,2.2/Ke,7.5,2,8,{color:"DARK_BLUISH_GRAY"}),e.addTile(y,2.2/Ke,.8,2,3,{color:"GUNMETAL"}),e.addGrille(y,2.2/Ke,14.5,2,3,{color:"GUNMETAL"}),e.addTile(y,-2.2/Ke-1,7.5,2,6,{color:"DARK_BLUISH_GRAY"}),e.addTile(y,2.2/Ke,-1.6,2,.6,{color:"MAGENTA"})):pn(e,y-1,y+1,2.2,2.6,3.5,11.5,l),e.addEngineNozzle(y,0,Zi-.2,2,1.7,4.6/Ke,{outerColor:"GUNMETAL",coreColor:"TRANS_ORANGE",coreMaterialOverride:n,coreMaterialKey:"revenant_engine",coreEmissive:2.6,ribs:2,segments:f})}const M=(E,y,v,C,G)=>{const N=co(v),R=co(C),L=Hr(v),F=Hr(C),Y=Vl(v),H=Vl(C),k=lo(v),z=lo(C),q=N+(L-N)*.6,J=R+(F-R)*.6;Mn(E,[Qt(y,Vo,v,q),Qt(y,Vo,v,k-.3),Qt(y,Vo,C,z-.3),Qt(y,Vo,C,J)],Vo*2,[1,0,0],a);for(const gt of[-1,1]){const V=[gt,0,0],Ct=Qt(y,gt*Wl,v,N),_t=Qt(y,gt*Wl,C,R),Mt=Qt(y,gt*si,v,L),xt=Qt(y,gt*si,C,F),Gt=Bs(Ct,Mt,.4),Rt=Bs(_t,xt,.4);Mn(E,[Ct,Gt,Rt],.3,[gt,0,-.4],l),Mn(E,[Ct,Rt,_t],.3,[gt,0,-.4],l),Mn(E,[Gt,Mt,xt],.35,[gt,0,-.4],r),Mn(E,[Gt,xt,Rt],.35,[gt,0,-.4],r);const W=v+(v<=or+.01?.8:.2),B=C-.2,nt=K=>Hr(K)+.22,Q=K=>Vl(K)-.15,tt=(K,st)=>nt(K)+(Q(K)-nt(K))*st,$=t&&!G?[[0,.55],[.6,1]]:[[0,1]];for(const[K,st]of $)Mn(E,[Qt(y,gt*si,W,tt(W,K)),Qt(y,gt*si,W,tt(W,st)),Qt(y,gt*si,B,tt(B,st)),Qt(y,gt*si,B,tt(B,K))],si-Vo,V,c);const pt=Qt(y,gt*si,v,Y),ut=Qt(y,gt*si,C,H),ht=Qt(y,gt*Yl,v,k),Tt=Qt(y,gt*Yl,C,z);Mn(E,[pt,ht,Tt],.35,[gt,0,.4],a),Mn(E,[pt,Tt,ut],.35,[gt,0,.4],a)}const j=Wo(y,0,-Cc,1);zr(E,Qt(y,0,v,N+.2*_h),Qt(y,0,C,R+.2*_h),Wl*2+.22,.5,j,l);const rt=(F-L)/(C-v),ft=v+(v<=or+.01?1:.15),vt=C-(G?.6:.15);zr(E,Qt(y,0,ft,Hr(ft)+.05),Qt(y,0,vt,Hr(vt)+.05),si*2+.1,.24,Wo(y,0,-rt,1),d);const dt=(z-k)/(C-v),lt=Math.sqrt(1+dt*dt);zr(E,Qt(y,0,v,k-.42*lt),Qt(y,0,C,z-.42*lt),Yl*2+.36,.84,Wo(y,0,-dt,1),u)},I=(E,y)=>{M(E,y,gs,bc,!0);const v=Af-1.5,C=lo(bc)+.5;Rn(E,Qt(y,0,je,C),Qt(y,0,je,v),1.25,1.25,{...a,segments:8}),Rn(E,Qt(y,0,je,C+1.6),Qt(y,0,je,C),.55,1.25,{...r,segments:8}),Rn(E,Qt(y,0,je,v),Qt(y,0,je,v-1.8),1.25,.6,{...r,segments:8}),Rn(E,Qt(y,0,je,v-1.6),Qt(y,0,je,-7.4),.34,.34,{...r,segments:t?10:6}),Rn(E,Qt(y,0,je,-7.6),Qt(y,0,je,-6),.5,.5,{...l,segments:t?10:6}),Rn(E,Qt(y,0,je,6.6),Qt(y,0,je,5.4),1.34,1.34,{...u,segments:8}),Rn(E,Qt(y,0,je,11),Qt(y,0,je,9.8),1.34,1.34,{...c,segments:8}),t&&(Rn(E,Qt(y,0,je,-3.2),Qt(y,0,je,-2.6),.46,.46,{...u,segments:10}),Rn(E,Qt(y,0,je,C+1.75),Qt(y,0,je,C+1.55),.42,.42,{...d,segments:10}))},P=[],U=[],w=[];for(const E of[1,-1]){const y={sy:E,oy:0};if(M(e,y,or,cu,!1),M(e,y,cu,gs,!1),pn(e,-1.35,1.35,E*2.4,E*3.3,co(3.3)+1.2,lo(3.3)-1,r),Rn(e,Qt(y,0,gs,co(gs)+1.4),Qt(y,0,gs,lo(gs)-1),.72,.72,{...r,segments:t?12:8}),t)for(const v of[-1,1]){e.addBrick(v*si,E*5/Ke,3.6,2,5,1,{color:"DARK_BLUISH_GRAY",rot:[0,0,-v*Math.PI*.5]}),e.addBrick(v*si,E*9.6/Ke,4,1,3,1,{color:"BLACK",rot:[0,0,-v*Math.PI*.5]});for(const C of[0,1.1]){const G=v*(si+.06);zr(e,Qt(y,G,7.6,7.2+C),Qt(y,G,6.4,8.4+C),.16,.36,Wo(y,0,1,1),u),zr(e,Qt(y,G,7.6,7.2+C),Qt(y,G,8.8,8.4+C),.16,.36,Wo(y,0,1,-1),u)}}for(const v of[-1,1])Mn(e,[Qt(y,0,2.55,-10.2),Qt(y,v*1.2,2.45,-2),Qt(y,0,4.4,co(4.4)+.2)],.35,Wo(y,v,1,-.3),r);if(t){const v=new ue({studScale:Ve,detail:i,seed:7150+E});I(v,{sy:E,oy:E*gs});const C=v.build(`RevenantBladeTip_${E>0?"D":"V"}`),G=new Xe;G.name=`RevenantBladeTipPivot_${E>0?"D":"V"}`,G.position.set(0,E*gs*Ve,0),G.add(C.group),G.updateMatrix(),U.push(...v.getPartBoxes(G.matrix)),P.push(G),w.push(C.group)}else I(e,y)}const T=e.build("BrickRevenant");for(const E of P)T.group.add(E);const A=wi([...e.getPartBoxes(),...U],.28*Ve);A.connected||console.warn(`[Revenant:${i}] ${A.detachedCount} detached parts in ${A.componentCount} components`,A.detachedBoxes.slice(0,6).map(E=>{const y=E.getCenter(new D).divideScalar(Ve);return`(${y.x.toFixed(1)},${y.y.toFixed(1)},${y.z.toFixed(1)})`}).join(" "));const b=1.9;return{id:"revenant",root:T.group,muzzles:[new D(0,je*Ve,-7.6*Ve),new D(0,-je*Ve,-7.6*Ve),new D(-2.1*Ve,-2.75*Ve,-27.4*Ve),new D(2.1*Ve,-2.75*Ve,-27.4*Ve)],torpedoMuzzles:[new D(-2.15*Ve,0,-15.4*Ve),new D(2.15*Ve,0,-15.4*Ve)],engineMeshes:T.engineMeshes,cockpitOffset:new D(0,1.2*Ve,-13.5*Ve),boundingRadius:Z2(T.group),brickColors:["BLACK","DARK_RED","GUNMETAL","DARK_BLUISH_GRAY","MAGENTA"].map(Le),updateAnimation:(E,y,v)=>{$2(T.engineMeshes,2.6,y,v);const C=.62+.38*Math.sin(y*2.6);s.emissiveIntensity=b*(.7+.6*C);const N=Vs.clamp(v?.bankAngle??0,-1.2,1.2)*.075+Math.sin(y*1.7)*.008;for(const R of P)R.rotation.z=N},dispose:()=>{T.group.traverse(E=>{E instanceof ve&&E.geometry.dispose()});for(const E of w)E.clear();for(const E of o)E.dispose()}}}const J2=.25,Xn=.4,oc=new D,Kl=new Re,rc=new en;function vh(i,t,e,n,s){return{o:new D(i,t*Xn,e),q:n.clone(),m:s}}function Rf(i){rc.setFromQuaternion(i,"YXZ");const t=e=>Math.abs(e)<1e-9?0:e;return[t(rc.x),t(rc.y),t(rc.z)]}function vs(i,t,e,n){return oc.set(t*i.m,e*Xn,n).applyQuaternion(i.q).add(i.o),[oc.x,oc.y/Xn,oc.z]}function rr(i,t){return Kl.copy(i.q),t&&Kl.multiply(t),Rf(Kl)}function Ns(i,t,e,n,s,o){const[a,r,c]=vs(t,0,e,0);i.addPolygonPlate(a,r,c,n.map(([l,u])=>[l*t.m,u]),s,{...o,rot:rr(t)})}function so(i,t,e,n,s,o,a,r,c,l=0){const[u,d,f]=vs(t,e,n,s),h=l!==0?new Re().setFromAxisAngle(new D(0,1,0),l*t.m):void 0;i.addBrick(u,d,f,o,a,r,{...c,rot:rr(t,h)})}function xh(i,t,e,n,s,o,a,r,c){const l=n[0]-e[0],u=n[1]-e[1],d=Math.hypot(l,u),f=Math.max(1,Math.round(d/o)),h=d/f,p=l/d,_=u/d,m=-_*r,g=p*r,S=Math.atan2(l,u);for(let x=0;x<f;x++){const M=(x+.5)*h;so(i,t,e[0]+p*M+m,s,e[1]+_*M+g,a,h-.12,1,c,S)}}function tv(i,t,e,n=e){const s=t[0]-i[0],o=t[1]-i[1],a=Math.hypot(s,o)||1,r=-o/a,c=s/a,l=Math.max(.03,e*.5),u=Math.max(.03,n*.5);return[[i[0]+r*l,i[1]+c*l],[t[0]+r*u,t[1]+c*u],[t[0]-r*u,t[1]-c*u],[i[0]-r*l,i[1]-c*l]]}function ac(i,t){const e=i.length;let n=0;for(let r=0;r<e;r++){const[c,l]=i[r],[u,d]=i[(r+1)%e];n+=c*d-u*l}const s=n>=0?1:-1,o=[];for(let r=0;r<e;r++){const[c,l]=i[r],[u,d]=i[(r+1)%e],f=u-c,h=d-l,p=Math.hypot(f,h)||1,_=typeof t=="number"?t:t[r];o.push({pa:c+s*-h/p*_,pb:l+s*f/p*_,ea:f,eb:h})}const a=[];for(let r=0;r<e;r++){const c=o[(r-1+e)%e],l=o[r],u=c.ea*l.eb-c.eb*l.ea;if(Math.abs(u)<1e-9){a.push([l.pa,l.pb]);continue}const d=((l.pa-c.pa)*l.eb-(l.pb-c.pb)*l.ea)/u;a.push([c.pa+d*c.ea,c.pb+d*c.eb])}return a}function Pe(i,t,e){return[i[0]+(t[0]-i[0])*e,i[1]+(t[1]-i[1])*e,i[2]+(t[2]-i[2])*e]}function Qi(i,t,e,n,s,o=0){const a=Xr(t[0],t[1],t[2],e),[r,c,l]=vs(a,0,(o-n*Xn)/Xn,0);i.addPolygonPlate(r,c,l,t.map(u=>Qo(a,u)),n,{...s,rot:rr(a)})}function Xr(i,t,e,n){const s=new D(...i),o=new D(...t).sub(s).normalize(),a=new D(...t).sub(s).cross(new D(...e).sub(s)).normalize();a.dot(new D(...n).sub(s))<0&&a.negate();const r=o.clone().cross(a),c=new Re().setFromRotationMatrix(new Nt().makeBasis(o,a,r));return{o:s,q:c,m:1}}function Qo(i,t){const e=new D(...t).sub(i.o).applyQuaternion(i.q.clone().invert());return[e.x,e.z]}function to(i,t,e,n,s,o){const a=new D(...t),r=new D(...e).sub(a),c=r.length(),l=new Re().setFromUnitVectors(new D(0,1,0),r.normalize());i.addCylinder(a.x,a.y/Xn,a.z,n,n,c/Xn,{...s,rot:Rf(l),segments:o,studs:!1})}const tr=[0,-19],wc=21.9,xs=3.4,ai=5.5,er=[5,19],Mh=[0,10.4],bf=Vs.degToRad(21),Fi=3.2,ev=i=>tr[1]+i*(xs-tr[1])/wc,nv=i=>xs+(wc-i)*(er[1]-xs)/(wc-er[0]),yi=ev(ai),Ti=nv(ai),zi=(wc-ai)/Math.cos(bf),iv=i=>yi+i*(xs-yi)/zi,Sh=i=>Ti+i*(xs-Ti)/zi,cc=1.35,yh=2.7;function sv(i){const t=i==="hero",e=new ue({studScale:J2,detail:i,seed:4207,studSegments:t?12:6}),n=le("TRANS_ORANGE",{emissive:cc,unique:!0}),s=le("TRANS_ORANGE",{emissive:cc,unique:!0}),o=le("TRANS_ORANGE",{emissive:yh,unique:!0}),a={color:"TRANS_ORANGE",materialOverride:n,materialKey:"shrike_ember_a",studs:!1},r={color:"TRANS_ORANGE",materialOverride:s,materialKey:"shrike_ember_b",studs:!1},c={color:"BLACK",studs:!1},l={color:"DARK_BLUISH_GRAY",studs:!1},u={color:"DARK_RED",studs:!1},d={color:"TRANS_ORANGE",emissive:2.6,studs:!1},f=new Re,h=new D(0,0,1),p=2.7,_=.55,m=[tr,[ai,yi],[ai,Ti],er,Mh],g=[tr,[ai,yi],[ai,yi+p],[0,tr[1]+2.5]],S=[[0,tr[1]+2.5],[ai,yi+p],[ai,Ti],er,Mh];for(const dt of[1,-1]){const lt=vh(0,Fi,0,f,dt);Ns(e,lt,0,m,1,l),Ns(e,lt,1,ac(g,[0,.15,.05,0]),1,u),Ns(e,lt,1,ac(S,[.05,.35,.7,.6,0]),1,c),Ns(e,lt,-1,ac(m,[1.4,.9,.2,1.3,0]),1,c);const gt=yi+p+.3,V=Ti-.8;for(const[Ct,_t]of[[0,.3],[.34,.64],[.68,1]]){const Mt=gt+(V-gt)*Ct,xt=gt+(V-gt)*_t;Ns(e,lt,1,tv([ai-.18,Mt],[ai-.18,xt],t?.24:.4),_,a)}if(t){so(e,lt,3.1,2,12.6,2,5,1,{color:"DARK_BLUISH_GRAY"}),so(e,lt,3.6,2,6.6,2,3,1,{color:"BLACK"}),so(e,lt,4.4,2,-6.4,1,3,1,{color:"BLACK"});const[Ct,_t,Mt]=vs(lt,3.6,2,2);e.addGrille(Ct,_t,Mt,1.6,3.2,{color:"GUNMETAL"});const[xt,Gt,Rt]=vs(lt,3.4,-1,4);e.addGrille(xt,Gt,Rt,1.6,4,{color:"GUNMETAL",rot:[Math.PI,0,0]}),xh(e,lt,[ai-.1,Ti-4.2],[er[0]-.05,er[1]-.45],1,2,.8,.45,l)}}for(const dt of[1,-1]){const lt=new Re().setFromAxisAngle(h,-dt*bf),gt=vh(dt*ai,Fi,0,lt,dt);Ns(e,gt,0,[[0,yi],[zi,xs],[0,Ti]],1,l),Ns(e,gt,-1,ac([[0,yi+1.2],[zi-3.2,xs],[0,Ti-1.2]],[1.5,1.7,.4]),1,c);const Mt=(Lt,jt,Z)=>{const[At,ot,mt]=vs(gt,Lt,jt,Z);return[At,ot*Xn,mt]},xt=2.2,Gt=-2,Rt=8.4,W=Mt(0,1,yi),B=Mt(zi-.4,1,xs),nt=Mt(0,1,Ti),Q=Mt(0,1+xt,Gt),tt=Mt(0,1+xt,Rt),$=(Lt,jt)=>Mt(Lt,40,jt),pt=(Lt,jt,Z)=>(At,ot)=>[Lt[0]+At*(jt[0]-Lt[0])+ot*(Z[0]-Lt[0]),Lt[1]+At*(jt[1]-Lt[1])+ot*(Z[1]-Lt[1]),Lt[2]+At*(jt[2]-Lt[2])+ot*(Z[2]-Lt[2])],ut=pt(W,B,Q),ht=pt(Q,B,tt),Tt=pt(nt,B,tt),K=$(5,-6),st=$(5,3),St=$(5,12);Qi(e,[ut(0,0),B,ut(0,.3)],K,1,u),Qi(e,[ut(0,.32),B,ut(0,.95)],K,1,c),Qi(e,[ht(0,.05),B,ht(0,.95)],st,1,c),Qi(e,[ht(0,.22),ht(.48,.12),ht(.48,.4),ht(0,.78)],st,1,c,Xn),Qi(e,[Tt(0,t?.17:.12),B,Tt(0,.95)],St,1,c);const yt=t?.11:.22;to(e,Pe(Q,B,.03),Pe(Q,B,.93),yt,r,t?6:4),to(e,Pe(tt,B,.03),Pe(tt,B,.93),yt,r,t?6:4),Qi(e,[Mt(0,0,yi+.2),Mt(0,1,yi+.2),Mt(0,1+xt,Gt),Mt(0,1+xt,Rt),Mt(0,1,Ti-.2),Mt(0,0,Ti-.2)],Mt(-5,1,3),1,c);const Zt=zi-2;if(Ns(e,gt,.4,[[zi-2.8,iv(zi-2.8)+.25],[zi+.5,xs],[zi-2.8,Sh(zi-2.8)-.25]],1.2,l),t){xh(e,gt,[.3,Ti-.05],[Zt-.6,Sh(Zt-.6)],1,2.2,.85,.6,l);const Lt=Xr(nt,B,tt,St),[jt,Z]=Qo(Lt,Tt(.12,.55));so(e,Lt,jt,0,Z,4,2,1,{color:"DARK_BLUISH_GRAY"});const[At,ot]=Qo(Lt,Tt(.4,.42)),[mt,Ut,Dt]=vs(Lt,At,0,ot);e.addGrille(mt,Ut,Dt,2.6,1.2,{color:"GUNMETAL",rot:rr(Lt)});const Jt=Xr(W,B,Q,K),[Kt,Yt]=Qo(Jt,ut(.1,.62));so(e,Jt,Kt,0,Yt,3,1,1,{color:"BLACK"});const Vt=Xr(Q,B,tt,st),[se,Ge]=Qo(Vt,ht(.08,.5));so(e,Vt,se,1,Ge,2,2,1,{color:"BLACK"});const[ui,Wi,qn]=vs(gt,4,-1,7);e.addGrille(ui,Wi,qn,1.4,3,{color:"GUNMETAL",rot:rr(gt,new Re().setFromAxisAngle(h,Math.PI))})}}const x=Fi+2,M=x*Xn,I=[0,M,-16.2],P=[3.9,M,-1],U=[-3.9,M,-1],w=[0,M+4.3,-2.6],T=[0,M+1.7,9.6],A=[0,M-2,-1],b=(dt,lt,gt)=>{const V=(dt[0]+lt[0]+gt[0])/3,Ct=(dt[1]+lt[1]+gt[1])/3,_t=(dt[2]+lt[2]+gt[2])/3;return[V*2-A[0],Ct*2-A[1],_t*2-A[2]]},E=[[I,P,w,c],[I,U,w,c],[P,T,w,c],[U,T,w,c]];for(const[dt,lt,gt,V]of E)Qi(e,[dt,lt,gt],b(dt,lt,gt),2.5,V);to(e,Pe(I,w,.06),w,.22,l,t?8:5),to(e,w,Pe(w,T,.96),.22,l,t?8:5);for(const dt of[P,U])to(e,Pe(I,dt,.05),Pe(I,dt,.97),.18,l,t?8:5);for(const dt of[P,U]){const lt=Pe(dt,T,.08),gt=Pe(dt,T,.7),V=Pe(Pe(w,T,.7),gt,.45),Ct=Pe(Pe(dt,w,.45),lt,.15);if(Qi(e,[lt,gt,V,Ct],b(dt,T,w),.6,u,.12),t){const _t=Xr(dt,T,w,b(dt,T,w)),[Mt,xt]=Qo(_t,Pe(Pe(dt,w,.62),Pe(T,w,.62),.3)),[Gt,Rt,W]=vs(_t,Mt,0,xt);e.addGrille(Gt,Rt,W,2.4,1,{color:"DARK_BLUISH_GRAY",rot:rr(_t)})}}for(const dt of[P,U]){const lt=Pe(I,w,.66),gt=Pe(Pe(dt,w,.66),lt,.08),V=Pe(I,w,.62),Ct=Pe(Pe(dt,w,.62),V,.08);Qi(e,[lt,gt,Ct,V],b(I,dt,w),.5,d,.06)}const y=(Fi-1)*Xn,v=[0,y,-12.5],C=[2.5,y,-3],G=[-2.5,y,-3],N=[0,y-2.1,-4.2],R=[0,y,8],L=[0,y+2,-3],F=(dt,lt,gt)=>{const V=(dt[0]+lt[0]+gt[0])/3,Ct=(dt[1]+lt[1]+gt[1])/3,_t=(dt[2]+lt[2]+gt[2])/3;return[V*2-L[0],Ct*2-L[1],_t*2-L[2]]};for(const[dt,lt,gt]of[[v,C,N],[v,G,N],[C,R,N],[G,R,N]])Qi(e,[dt,lt,gt],F(dt,lt,gt),2,l);to(e,N,Pe(N,R,.94),.2,u,t?8:5),to(e,Pe(v,N,.1),N,.2,u,t?8:5);const Y=(y-1)/Xn;if(e.addBar(0,Y,-9,2.6,.62,{color:"DARK_RED",segments:t?12:8}),e.addBar(0,Y,-10.35,.3,.42,{color:"BLACK",segments:t?12:8}),t)for(const dt of[1,-1])e.addBar(dt*1.5,(y-.35)/Xn,1.5,6,.22,{color:"GUNMETAL",segments:8}),e.addBar(dt*1.5,(y-.35)/Xn,-1.7,.5,.34,{color:"DARK_RED",segments:8});const H=Fi+2.6;e.addTaperedWedge(0,Fi-1,9.6,5,3,8.2,6,5,{color:"GUNMETAL",yFrontOffsetPlates:1}),e.addEngineNozzle(0,H,11.6,2.1,1.75,6,{outerColor:"BLACK",coreColor:"TRANS_ORANGE",coreMaterialOverride:o,coreMaterialKey:"shrike_engine",ribs:3,segments:t?20:10}),e.addBar(0,H,12,.5,2.25,{color:"DARK_RED",segments:t?16:8}),t&&(e.addGrille(0,Fi+7.2,10.2,2,1.6,{color:"DARK_BLUISH_GRAY"}),e.addPlate(0,Fi+7.2,8.4,2,2,{color:"GUNMETAL"}));const k=3.5,z=Fi-2.2;for(const dt of[1,-1])if(e.addTaperedWedge(dt*k,Fi-3.2,-11.4,1.9,1.3,2.3,1.7,6.4,{color:"GUNMETAL",yFrontOffsetPlates:.3}),e.addBar(dt*k,z,-16.4,4.2,.3,{color:"DARK_BLUISH_GRAY",segments:t?12:6}),e.addBar(dt*k,z,-18.3,1,.42,{color:"GUNMETAL",segments:t?12:6}),t){e.addBar(dt*k,z,-15,.4,.44,{color:"DARK_RED",segments:12});for(let lt=0;lt<3;lt++)e.addBar(dt*k,z,-17.4+lt*.55,.22,.38,{color:"GUNMETAL",segments:12});e.addGrille(dt*k,Fi-3.2,-9.6,1.2,1.6,{color:"DARK_BLUISH_GRAY",rot:[Math.PI,0,0]})}const q=e.checkConnectivity();q.connected||console.warn(`[Shrike] connectivity: ${q.detachedCount} detached parts in ${q.componentCount} groups`);const J=e.build("BrickShrike"),j=J.group;j.updateMatrixWorld(!0);const ft=new cn().setFromObject(j).getBoundingSphere(new Ci),vt=Number((ft.radius+ft.center.length()).toFixed(2));return{id:"shrike",root:j,muzzles:[e.toLocalPos(-k,z,-18.8),e.toLocalPos(k,z,-18.8)],torpedoMuzzles:[e.toLocalPos(0,Y,-10.6)],engineMeshes:J.engineMeshes,cockpitOffset:e.toLocalPos(0,x+6.5,-6.5),boundingRadius:vt,brickColors:[1777960,7106152,7474703,4079682],updateAnimation:(dt,lt,gt)=>{const V=gt?.throttle??.55,Ct=gt?.boosting?1.5:1,_t=1+Math.sin(lt*17)*.05;o.emissiveIntensity=yh*(.72+V*.5)*Ct*_t;const Mt=.5+.5*Math.sin(lt*1.35),xt=.5+.5*Math.sin(lt*1.35-1.1);n.emissiveIntensity=cc*(.4+.8*Mt),s.emissiveIntensity=cc*(.4+.8*xt)},dispose:()=>{j.traverse(dt=>{dt instanceof ve&&dt.geometry.dispose()}),n.dispose(),s.dispose(),o.dispose()}}}const Je=.25,ye=.4,Th=new Nt,lc=new en;function On(i){return new D(i[0],i[1],i[2])}function Pu(i,t,e){return Th.makeBasis(i,t,e),lc.setFromRotationMatrix(Th,"YXZ"),[lc.x,lc.y,lc.z]}function rn(i,t,e,n,s,o,a,r){const c=Math.min(n,s);i.addBrick((t+e)*.5,c/ye,(o+a)*.5,Math.abs(e-t),Math.abs(a-o),Math.abs(s-n)/ye,{studs:!1,...r})}function We(i,t,e,n,s){const o=t.map(On),a=new D;for(const f of o)a.add(f);a.divideScalar(o.length);const r=new D;for(let f=0;f<o.length;f++){const h=o[f],p=o[(f+1)%o.length];r.x+=(h.y-p.y)*(h.z+p.z),r.y+=(h.z-p.z)*(h.x+p.x),r.z+=(h.x-p.x)*(h.y+p.y)}r.normalize(),r.dot(On(n))<0&&r.negate();const c=new D().subVectors(o[1],o[0]);c.addScaledVector(r,-c.dot(r)).normalize();const l=new D().crossVectors(c,r),u=o.map(f=>{const h=f.clone().sub(a);return[h.dot(c),h.dot(l)]}),d=a.clone().addScaledVector(r,-e);i.addPolygonPlate(d.x,d.y/ye,d.z,u,e/ye,{...s,rot:Pu(c,r,l)})}function oi(i,t,e,n,s,o,a){const r=On(t),c=On(e),l=new D().subVectors(c,r),u=l.length();l.normalize();const d=On(o);d.addScaledVector(l,-d.dot(l)).normalize();const f=new D().crossVectors(d,l),h=r.clone().add(c).multiplyScalar(.5).addScaledVector(d,-s*.5);i.addBrick(h.x,h.y/ye,h.z,n,u,s/ye,{studs:!1,...a,rot:Pu(f,d,l)})}function Cn(i,t,e,n,s,o){const a=On(t),r=On(e),c=new D().subVectors(r,a),l=c.length();c.normalize();const u=Math.abs(c.y)<.9?new D(0,1,0):new D(1,0,0),d=new D().crossVectors(u,c).normalize(),f=new D().crossVectors(d,c);i.addCylinder(a.x,a.y/ye,a.z,n,s,l/ye,{studs:!1,...o,rot:Pu(d,c,f)})}function tn(i,t,e){return[i[0]+(t[0]-i[0])*e,i[1]+(t[1]-i[1])*e,i[2]+(t[2]-i[2])*e]}function ov(i,t,e,n){const s=n?.throttle??.55,o=n?.boosting?1.55:1,a=1+Math.sin(e*18)*.05,r=t*(.76+s*.52)*o*a;for(const c of i){const l=c.material;l instanceof Pn&&(l.emissiveIntensity=r)}}function rv(i){i.updateMatrixWorld(!0);const t=new cn().setFromObject(i);if(t.isEmpty())return 7;const e=t.getBoundingSphere(new Ci);return Number((e.radius+e.center.length()).toFixed(2))}const kr=[[0,-28],[7,-13],[11,3],[11,17],[8,23],[-8,23],[-11,17],[-11,3],[-7,-13]],Xl=[[0,-22],[4.2,-12],[7.2,3],[7.2,16.5],[5.2,21],[-5.2,21],[-7.2,16.5],[-7.2,3],[-4.2,-12]],Eh=[[0,-21],[4,-11],[7.6,3],[7.6,16.5],[5.4,21],[-5.4,21],[-7.6,16.5],[-7.6,3],[-4,-11]],we=2.6,Yo=-2.4,hs=[[2.4,16],[7,18.2],[11.6,18.4],[15.6,16.4],[18.8,13],[21,8.6],[22.1,3.6],[22,-1.4],[21,-6.2]],av=[4,3.8,3.5,3.2,2.9,2.7,2.5,2.4],cv=[3.8,3.5,3.2,3,2.8,2.6,2.4,2.3],ql=15,wn=2.3,fs=5.5,ji=23.5,ri=20.2;function lv(i){const t=i==="hero",e=new ue({studScale:Je,detail:i,seed:7301}),n=le("TRANS_ORANGE",{emissive:2.6,unique:!0}),s=le("TRANS_ORANGE",{emissive:1.8,unique:!0}),o=[n,s],a={color:"BLACK",studs:!1},r={color:"GUNMETAL",studs:!1},c={color:"DARK_RED",studs:!1},l={color:"DARK_BLUISH_GRAY",studs:!1},u={color:"DARK_ORANGE",studs:!1},d={color:"TRANS_ORANGE",materialOverride:s,materialKey:"stinger_ember",studs:!1},f=t?14:8,h=(R,L,F,Y,H,k,z,q,J)=>{const j=L.length,rt=(k+1)%j,ft=[L[k][0],F,L[k][1]],vt=[L[rt][0],F,L[rt][1]],dt=[Y[rt][0],H,Y[rt][1]],lt=[Y[k][0],H,Y[k][1]],gt=[(ft[0]+vt[0])*.5,q,(ft[2]+vt[2])*.5+2],V=On(ft),Ct=new D().subVectors(On(vt),V).cross(new D().subVectors(On(dt),V));Ct.lengthSq()>1e-6&&Math.abs(Ct.normalize().dot(new D().subVectors(On(lt),V)))<.04?We(R,[ft,vt,dt,lt],z,gt,J):(On(ft).distanceTo(On(vt))>.01&&We(R,[ft,vt,dt],z,gt,J),On(dt).distanceTo(On(lt))>.01&&We(R,[ft,dt,lt],z,gt,J))},p=.5,_=Xl.map(([R,L],F)=>[R+(kr[F][0]-R)*p,L+(kr[F][1]-L)*p]),m=we*(1-p);for(let R=0;R<kr.length;R++){const L=R===4;h(e,Xl,we,_,m,R,.6,6,L?r:a),h(e,_,m,kr,0,R,.6,6,L?r:l),h(e,kr,0,Eh,Yo,R,.6,-6,a)}We(e,Xl.map(([R,L])=>[R,we,L]),.8,[0,1,0],a),We(e,Eh.map(([R,L])=>[R,Yo,L]),.8,[0,-1,0],a),rn(e,-6.5,6.5,-1.6,1.8,-6,19,a),rn(e,-2.5,2.5,-1.4,1.6,-18,-6,a);for(const R of[-1,1])oi(e,[R*7.4,0,-12.1],[R*10.9,0,2.6],.28,.28,[0,1,0],d),t&&oi(e,[R*11,0,3.6],[R*11,0,16.4],.28,.28,[0,1,0],d);if(t){e.addPlate(0,we/ye,-3.5,6,6,{color:"DARK_BLUISH_GRAY",studStep:1}),e.addTile(0,we/ye,3.5,6,4,{color:"BLACK"}),e.addGrille(-3.6,we/ye,9.5,3,4,{color:"GUNMETAL"}),e.addGrille(3.6,we/ye,9.5,3,4,{color:"GUNMETAL"}),e.addTile(0,we/ye,9.5,2,4,{color:"DARK_RED"});for(const R of[-1,1])e.addTile(R*5.6,we/ye,-1,2,6,{color:"DARK_RED"}),e.addPlate(R*5.8,we/ye,7.5,2,3,{color:"DARK_BLUISH_GRAY"}),e.addPlate(R*2.6,we/ye,-9,1,3,{color:"DARK_BLUISH_GRAY"}),e.addPlate(R*4.6,we/ye,13.5,1,4,{color:"DARK_BLUISH_GRAY"})}else{rn(e,-3,3,we,we+.4,-6.5,-.5,l);for(const R of[-1,1])rn(e,R*4.6,R*6.6,we,we+.4,-4,2,c)}if(rn(e,-3.5,3.5,Yo-.4,Yo,-8,6,r),t)for(const R of[-1,1])rn(e,R*4.2,R*6.4,Yo-.4,Yo,0,14,l);{const R=we-.4,L=[-1.9,R,-18.5],F=[1.9,R,-18.5],Y=[-3.8,R,-7.5],H=[3.8,R,-7.5],k=[-1.5,5.3,-15.2],z=[1.5,5.3,-15.2],q=[-2.6,5.8,-8.4],J=[2.6,5.8,-8.4];We(e,[L,F,z,k],.5,[0,.6,-1],a),We(e,[k,z,J,q],.5,[0,1,0],a),We(e,[F,H,J,z],.5,[1,.4,0],r),We(e,[Y,L,k,q],.5,[-1,.4,0],r),We(e,[Y,H,J,q],.5,[0,.2,1],a),rn(e,-1.8,1.8,we-.5,5,-15,-8.5,a),We(e,[[-1.9,5.45,-15.6],[1.9,5.45,-15.6],[2.8,5.95,-12.4],[-2.8,5.95,-12.4]],.5,[0,1,-.3],c);const j=tn(L,k,.6),rt=tn(F,z,.6),ft=tn(F,z,.84),vt=tn(L,k,.84),dt=lt=>[lt[0],lt[1]+.05,lt[2]-.08];We(e,[dt(j),dt(rt),dt(ft),dt(vt)],.3,[0,.6,-1],d);for(const lt of[-1,1]){const gt=tn(lt>0?F:L,lt>0?H:Y,.15),V=tn(lt>0?F:L,lt>0?H:Y,.85),Ct=tn(lt>0?z:k,lt>0?J:q,.15),_t=tn(lt>0?z:k,lt>0?J:q,.85),Mt=xt=>[xt[0]+lt*.08,xt[1],xt[2]];We(e,[Mt(tn(gt,Ct,.15)),Mt(tn(V,_t,.15)),Mt(tn(V,_t,.5)),Mt(tn(gt,Ct,.5))],.3,[lt,.4,0],l)}t&&oi(e,[0,5.95,-8.6],[0,5.55,-12.6],.5,.25,[0,1,.07],r)}for(const R of[-1,1]){const L=R*ql;Cn(e,[L,0,fs],[L,0,ji],wn,wn,{...a,segments:8}),Cn(e,[L,0,fs],[L,0,fs-5.5],wn,.35,{...l,segments:8}),Cn(e,[L,0,fs+2.2],[L,0,fs+1.2],wn+.12,wn+.12,{...c,segments:8}),Cn(e,[L,0,ji-3],[L,0,ji-4.4],wn+.12,wn+.12,{...r,segments:8}),We(e,[[R*10.6,.45,3.5],[R*10.6,.45,17.5],[R*(ql-1.2),.45,19.5],[R*(ql-1.2),.45,8.5]],.9,[0,1,0],l),oi(e,[L,wn-.1,fs+3],[L,wn-.1,ji-1],1.4,.5,[0,1,0],c),oi(e,[L+R*(wn-.05),0,fs+3.5],[L+R*(wn-.05),0,ji-5],.24,.3,[R,0,0],d),t&&(e.addGrille(L,(wn+.3)/ye,ji-6.5,1,3,{color:"GUNMETAL"}),e.addPlate(L,(wn+.3)/ye,fs+6,1,4,{color:"DARK_BLUISH_GRAY"}),e.addPlate(L-R*1.6,-.2/ye,fs+9,1,6,{color:"DARK_BLUISH_GRAY",rot:[0,0,R*Math.PI*.5]}),We(e,[[L,-wn+.3,ji-7],[L,-wn+.3,ji-1],[L,-wn-2.2,ji-.5]],.5,[R,0,0],c)),e.addEngineNozzle(L,0,ji-.2,2,1.75,3.6/ye,{outerColor:"GUNMETAL",coreColor:"TRANS_ORANGE",coreMaterialOverride:n,coreMaterialKey:"stinger_engine",coreEmissive:2.6,ribs:2,segments:f})}{rn(e,-4,4,we-.4,5.6,13.4,17.6,a),We(e,[[-4.6,we-.2,10.4],[4.6,we-.2,10.4],[4,5.6,13.4],[-4,5.6,13.4]],.6,[0,1,-1],l);for(const L of[-1,1])We(e,[[L*4.6,we-.2,10.4],[L*4,5.6,13.4],[L*4,5.6,17.6],[L*5,we-.2,17.6]],.6,[L,.5,0],r);t&&(e.addGrille(0,5.6/ye,15.5,3,2,{color:"GUNMETAL"}),oi(e,[-4.25,4.1,13.6],[-4.25,4.1,17.4],.2,.3,[0,1,0],u),oi(e,[4.25,4.1,13.6],[4.25,4.1,17.4],.2,.3,[0,1,0],u));const R=2.9;for(const L of[-1,1]){for(const F of[ri-2.2,ri+2.2])rn(e,L*R-.35,L*R+.35,we-.4,8,F-.35,F+.35,r);if(rn(e,L*R-.4,L*R+.4,7.6,8.3,ri-2.6,ri+2.6,r),t)for(let F=0;F<4;F++){const Y=we+.6+F*1.3;rn(e,L*(R+.36),L*(R+.5),Y,Y+.6,ri-1.85,ri+1.85,F%2===0?u:a)}}rn(e,-3.3,3.3,7.6,8.3,ri-2.6,ri-1.8,r),rn(e,-3.3,3.3,7.6,8.3,ri+1.8,ri+2.6,r);for(let L=0;L<4;L++){const F=we+.15+L*1.3;e.addCylinder(0,F/ye,ri,1.75,1.75,.85/ye,{color:"DARK_RED",studs:!1,segments:t?12:8}),e.addCylinder(0,(F+.85)/ye,ri,1.2,1.2,.3/ye,{color:"BLACK",studs:!1,segments:t?12:8}),t&&e.addCylinder(0,(F+.3)/ye,ri,1.82,1.82,.25/ye,{...d,segments:12})}if(rn(e,-3.6,3.6,-1.9,2,21.5,23.6,a),rn(e,-2.4,2.4,-1.1,1.3,23.5,23.75,r),t)for(let L=0;L<8;L++){const F=-3.6+L*.9;rn(e,F+.03,F+.87,1.4,2,23.5,23.85,L%2===0?u:a),rn(e,F+.03,F+.87,-1.9,-1.3,23.5,23.85,L%2===0?a:u)}else rn(e,-3.6,3.6,1.4,2,23.5,23.8,u),rn(e,-3.6,3.6,-1.9,-1.3,23.5,23.8,u);e.addCylinder(0,-.6/ye,23.4,.9,.9,.3/ye,{...d,rot:[Math.PI*.5,0,0],segments:t?12:8})}const g=[0,hs[0][0],hs[0][1]],S=[0,hs[hs.length-1][0],hs[hs.length-1][1]],x=new D(0,-.12,-1).normalize(),M=(R,L)=>{const F=(Y,H)=>[-L[0],Y-L[1],H-L[2]];for(let Y=0;Y<hs.length-1;Y++){const[H,k]=hs[Y],[z,q]=hs[Y+1],J=q-k,j=z-H,rt=Math.hypot(J,j),ft=J/rt,vt=j/rt,dt=vt,lt=-ft,gt=av[Y],V=cv[Y],Ct=.32,_t=F(H+vt*Ct,k+ft*Ct),Mt=F(z-vt*Ct,q-ft*Ct),xt=[0,lt,dt];oi(R,_t,Mt,gt,V,xt,a);const Gt=V*.5+.18,Rt=[_t[0],_t[1]+lt*Gt,_t[2]+dt*Gt],W=[Mt[0],Mt[1]+lt*Gt,Mt[2]+dt*Gt];oi(R,tn(Rt,W,-.05),tn(W,Rt,-.02),gt+.5,.5,xt,c);const B=tn(Rt,W,.12),nt=tn(Rt,W,.78),Q=1.1+V*.28,tt=[B[0],B[1]+lt*Q-vt*.9,B[2]+dt*Q-ft*.9],$=[B[0],B[1]+lt*.2,B[2]+dt*.2],pt=[nt[0],nt[1]+lt*.2,nt[2]+dt*.2];We(R,[[.3,$[1],$[2]],[.3,pt[1],pt[2]],[.3,tt[1],tt[2]]],.6,[1,0,0],Y%2===0?l:c);for(const K of[-1,1]){const st=[K*(gt*.5+.1),_t[1],_t[2]],St=[K*(gt*.5+.1),Mt[1],Mt[2]];oi(R,tn(st,St,.1),tn(St,st,.1),.3,V*.55,xt,l)}const ut=gt+.3,ht=V*.36,Tt=F(H,k);if(Cn(R,[-ut*.5,Tt[1],Tt[2]],[ut*.5,Tt[1],Tt[2]],ht,ht,{...r,segments:t?10:6}),t&&Y%2===1&&(Cn(R,[-ut*.5-.05,Tt[1],Tt[2]],[-ut*.5+.35,Tt[1],Tt[2]],ht+.12,ht+.12,{...u,segments:10}),Cn(R,[ut*.5-.35,Tt[1],Tt[2]],[ut*.5+.05,Tt[1],Tt[2]],ht+.12,ht+.12,{...u,segments:10})),t&&Y>=2){const K=[0,_t[1]-lt*(V*.5+.02),_t[2]-dt*(V*.5+.02)],st=[0,Mt[1]-lt*(V*.5+.02),Mt[2]-dt*(V*.5+.02)];oi(R,tn(K,st,.25),tn(st,K,.25),gt*.45,.2,xt,d)}}},I=(R,L)=>{const F=(H,k=0,z=0)=>[k-L[0],S[1]+x.y*H+z-L[1],S[2]+x.z*H-L[2]];Cn(R,F(-.8),F(1.2),1.4,2.2,{...r,segments:8}),Cn(R,F(1.2),F(7),2.2,2.2,{...a,segments:8}),Cn(R,F(7),F(8.8),2.2,1.3,{...r,segments:8}),Cn(R,F(2.4),F(3.7),2.2+.14,2.2+.14,{...c,segments:8}),Cn(R,F(5),F(5.7),2.2+.14,2.2+.14,{...u,segments:8}),oi(R,F(.6,0,2.2-.1),F(7.6,0,2.2-.3),2.8,.7,[0,1,-.1],c);{const H=F(1.2,.3,2.7),k=F(6,.3,2.2+.45),z=F(0,.3,2.2+2);We(R,[H,k,z],.6,[1,0,0],l)}for(const H of[-1,1])We(R,[F(1.6,H*(2.2+.2),.9),F(6.8,H*(2.2+.2),.7),F(6.8,H*(2.2+.2),-.9),F(1.6,H*(2.2+.2),-1.2)],.5,[H,0,0],r);We(R,[F(4,.35,-2.2+.2),F(7.6,.35,-2.2+.4),F(8.6,.35,-2.2-1.5)],.7,[1,0,0],c);for(const H of[-.75,.75])Cn(R,F(8.4,H),F(15.6,H),.45,.45,{...r,segments:t?10:6}),Cn(R,F(14.2,H),F(15.9,H),.62,.62,{...l,segments:t?10:6}),t&&(Cn(R,F(10.6,H),F(11.2,H),.6,.6,{...a,segments:10}),Cn(R,F(12.2,H),F(12.6,H),.58,.58,{...u,segments:10}));for(const H of[-1,1]){const k=F(2.2,H*2.6500000000000004,0),z=F(6.4,H*(2.2+.45),0);oi(R,k,z,.3,.45,[0,1,0],d)}},P={},U=[],w=[];if(t){const R=new ue({studScale:Je,detail:i,seed:7350});M(R,g);const L=R.build("StingerTail"),F=new Xe;F.name="StingerTailPivot",F.position.set(g[0]*Je,g[1]*Je,g[2]*Je),F.add(L.group);const Y=new ue({studScale:Je,detail:i,seed:7360});I(Y,S);const H=Y.build("StingerHead"),k=new Xe;k.name="StingerHeadPivot",k.position.set((S[0]-g[0])*Je,(S[1]-g[1])*Je,(S[2]-g[2])*Je),k.add(H.group),F.add(k),F.updateMatrix(),k.updateMatrix(),U.push(...R.getPartBoxes(F.matrix)),U.push(...Y.getPartBoxes(F.matrix.clone().multiply(k.matrix))),P.tail=F,P.head=k,w.push(L.group,H.group)}else M(e,[0,0,0]),I(e,[0,0,0]);const T=e.build("BrickStinger");P.tail&&T.group.add(P.tail);const A=-10.4*Je;T.group.position.y=A;const b=new Xe;b.name="BrickStingerRoot",b.add(T.group);const E=wi([...e.getPartBoxes(),...U],.28*Je);E.connected||console.warn(`[Stinger:${i}] ${E.detachedCount} detached parts in ${E.componentCount} components`,E.detachedBoxes.slice(0,6).map(R=>{const L=R.getCenter(new D).divideScalar(Je);return`(${L.x.toFixed(1)},${L.y.toFixed(1)},${L.z.toFixed(1)})`}).join(" "));const y=16,v=R=>new D(R*Je,(S[1]+x.y*y)*Je+A,(S[2]+x.z*y)*Je),C=P.head?P.head.position.clone():new D;let G=0;const N=1.8;return{id:"stinger",root:b,muzzles:[v(-.7),v(.7)],torpedoMuzzles:[new D(0,-.6*Je+A,24*Je)],engineMeshes:T.engineMeshes,cockpitOffset:new D(0,4*Je+A,-12*Je),boundingRadius:rv(b),brickColors:["BLACK","DARK_BLUISH_GRAY","DARK_RED","GUNMETAL","DARK_ORANGE"].map(Le),updateAnimation:(R,L,F)=>{ov(T.engineMeshes,2.6,L,F),s.emissiveIntensity=N*(.8+.2*Math.sin(L*1.9));const Y=Vs.clamp(F?.fireRecoil??0,0,1);if(G=Math.max(Y,G-Math.min(1,R*5)*G),P.tail){const H=Vs.clamp(F?.bankAngle??0,-1.2,1.2);P.tail.rotation.y=Math.sin(L*.85)*.045-H*.05,P.tail.rotation.z=Math.sin(L*.85+.7)*.025+H*.03,P.tail.rotation.x=G*.035}P.head&&P.head.position.copy(C).addScaledVector(x,-G*.9*Je)},dispose:()=>{T.group.traverse(R=>{R instanceof ve&&R.geometry.dispose()});for(const R of w)R.clear();for(const R of o)R.dispose()}}}const $l=.25,Ye=.4,uc=new D,Ah=new Re,dc=new en;function Cf(i){dc.setFromQuaternion(i,"YXZ");const t=e=>Math.abs(e)<1e-9?0:e;return[t(dc.x),t(dc.y),t(dc.z)]}function Oc(i,t,e,n){return uc.set(t*i.m,e*Ye,n).applyQuaternion(i.q).add(i.o),[uc.x,uc.y/Ye,uc.z]}function zc(i,t){return Ah.copy(i.q),Cf(Ah)}function hc(i,t,e,n,s,o){const[a,r,c]=Oc(t,0,e,0);i.addPolygonPlate(a,r,c,n.map(([l,u])=>[l*t.m,u]),s,{...o,rot:zc(t)})}function Zl(i,t,e,n,s,o,a,r,c){const[l,u,d]=Oc(t,e,n,s);i.addBrick(l,u,d,o,a,r,{...c,rot:zc(t)})}function lu(i,t,e,n){const s=new D(...i),o=new D(...t).sub(s).normalize(),a=new D(...t).sub(s).cross(new D(...e).sub(s)).normalize();a.dot(new D(...n).sub(s))<0&&a.negate();const r=o.clone().cross(a),c=new Re().setFromRotationMatrix(new Nt().makeBasis(o,a,r));return{o:s,q:c,m:1}}function Mc(i,t){const e=new D(...t).sub(i.o).applyQuaternion(i.q.clone().invert());return[e.x,e.z]}function fc(i,t,e,n,s,o=0){const a=lu(t[0],t[1],t[2],e),[r,c,l]=Oc(a,0,(o-n*Ye)/Ye,0);i.addPolygonPlate(r,c,l,t.map(u=>Mc(a,u)),n,{...s,rot:zc(a)})}function Ql(i,t,e,n,s,o){const a=new D(...t),r=new D(...e).sub(a),c=r.length(),l=new Re().setFromUnitVectors(new D(0,1,0),r.normalize());i.addCylinder(a.x,a.y/Ye,a.z,n,n,c/Ye,{...s,rot:Cf(l),segments:o,studs:!1})}function Fs(i,t,e){return[i[0]+(t[0]-i[0])*e,i[1]+(t[1]-i[1])*e,i[2]+(t[2]-i[2])*e]}function uv(i){let t=0,e=0,n=0;for(const s of i)t+=s[0],e+=s[1],n+=s[2];return[t/i.length,e/i.length,n/i.length]}const Ko=5,Yn=12,Ln=-19,jl=.5,pc=[[0,1],[1.6,3],[3.2,1.2],[3.2,-1.2],[1.6,-3],[0,-1]],mc=.62,Vr=-24.6,Mi=8.4,Si=3.1,Ji=1.4,Gs=10,Wr=23,Rh=1.45,bh=1.5,Ch=2.8,dv=Vs.degToRad(2.2);function hv(i){const t=i==="hero",e=t?12:6,n=new ue({studScale:$l,detail:i,seed:5113,studSegments:e}),s=le("TRANS_RED",{emissive:Rh,unique:!0}),o=le("TRANS_ORANGE",{emissive:bh,unique:!0}),a=le("TRANS_ORANGE",{emissive:Ch,unique:!0}),r={color:"TRANS_RED",materialOverride:s,materialKey:"talon_strip",studs:!1},c={color:"TRANS_ORANGE",materialOverride:o,materialKey:"talon_ember",studs:!1},l={color:"BLACK",studs:!1},u={color:"DARK_BLUISH_GRAY",studs:!1},d={color:"DARK_RED",studs:!1},f={color:"GUNMETAL",studs:!1},h={color:"TRANS_ORANGE",emissive:2.4,studs:!1},p=[[-Mi+Ji,-Si],[Mi-Ji,-Si],[Mi,-Si+Ji],[Mi,Si-Ji],[Mi-Ji,Si],[-Mi+Ji,Si],[-Mi,Si-Ji],[-Mi,-Si+Ji]];n.addPolygonPlate(0,0,Gs,p.map(([H,k])=>[H,-k]),(Wr-Gs)/Ye,{...f,rot:[Math.PI/2,0,0]});const _=Si/Ye,m=-Si/Ye;n.addTile(-3.6,_,17,4.8,11,l),n.addTile(3.6,_,17,4.8,11,l),n.addTile(0,_,19.6,2,5.8,d);for(const H of[1,-1])n.addTile(H*6.3,_,17,.34,10.4,c,.8);for(const[H,k]of p){const z=Math.abs(k)>Si-.01?.2:.22;Ql(n,[H*.995,k*.99,Gs+.3],[H*.995,k*.99,Wr-.3],z,u,t?8:4)}if(t)for(const H of[1,-1])n.addPlate(H*3.6,_+1,20.8,4,2,{color:"DARK_BLUISH_GRAY"}),n.addPlate(H*4.6,_+1,13.4,2,2,{color:"BLACK"}),n.addGrille(H*(Mi+.02),0,18,3,2,{color:"DARK_BLUISH_GRAY",rot:[0,0,-H*Math.PI/2]}),n.addGrille(H*(Mi+.02),0,14.6,3,2,{color:"DARK_BLUISH_GRAY",rot:[0,0,-H*Math.PI/2]}),n.addBrick(H*(Mi+.2),-.5/Ye,21.4,.4,2.2,1/Ye*1,d),n.addGrille(H*3.6,m-1,13.6,3,2.4,{color:"GUNMETAL",rot:[Math.PI,0,0]});n.addBrick(-3.6,m-1,16.6,4.8,11.4,1,l),n.addBrick(3.6,m-1,16.6,4.8,11.4,1,l),n.addBrick(0,m-1,17,2.2,10,1,d);const g=3.8;for(const H of[1,-1])n.addEngineNozzle(H*g,0,Wr-.4,2.35,2,7.5,{outerColor:"BLACK",coreColor:"TRANS_ORANGE",coreMaterialOverride:a,coreMaterialKey:"talon_engine",ribs:2,segments:t?18:10});n.addBrick(0,-5.5,Wr+1,.8,2.4,11,d);for(const H of[1,-1])n.addBar(H*g,0,Wr+.1,.5,2.6,{color:"DARK_BLUISH_GRAY",segments:t?18:10});const S=-1.3/Ye;for(const H of[1,-1])n.addBar(H*2.4,S,Gs-.4,1,.75,{color:"DARK_RED",segments:t?12:8}),n.addBar(H*2.4,S,Gs-.95,.2,.52,{color:"BLACK",segments:t?12:8});n.addTile(0,-3.5/Ye,Gs-.2,7,.6,u,2);const x=9.8;n.addTaperedWedge(0,_,x,6.6,3.2,3,2,12,{color:"BLACK",yFrontOffsetPlates:-1});const M=H=>_+1+2*(H-3.8)/12,I=4.4,P=9,U=15.3;n.addTaperedWedge(0,M(P),(I+P)/2,3.5,3.05,.5,.5,P-I,{...h,yFrontOffsetPlates:M(I)-M(P)}),n.addTaperedWedge(0,M(U),(P+U)/2,5.4,3.4,.5,.5,U-P,{color:"BLACK",yFrontOffsetPlates:M(P)-M(U)}),n.addTaperedWedge(0,_+3.5,x+.4,5.8,2.3,3.4,1,10,{color:"GUNMETAL",yFrontOffsetPlates:-1.8}),n.addTaperedWedge(0,_+6.5,x+1.6,1.2,.8,1,.6,7,{color:"DARK_RED",yFrontOffsetPlates:-1.4});for(const H of[1,-1])n.addTurbineIntake(H*3.4,_+2.8,14.2,.62,.72,3.4/Ye,{outerColor:"GUNMETAL",rot:[0,0,0],segments:t?12:6});t&&(n.addPlate(0,_,x+7.4,4,2,{color:"GUNMETAL"}),n.addGrille(-2.2,_+3.5,x+6.2,1.2,2,{color:"DARK_BLUISH_GRAY"}),n.addGrille(2.2,_+3.5,x+6.2,1.2,2,{color:"DARK_BLUISH_GRAY"}));const w=Vs.degToRad(35);for(const H of[1,-1])for(const k of[1,-1]){const z=H*(Mi-Ji*.5),q=k*(Si-Ji*.5),J=new D(H*Math.cos(w),k*Math.sin(w),0),j=new D(-J.y,J.x,0),rt=new Re().setFromRotationMatrix(new Nt().makeBasis(J,j,J.clone().cross(j))),ft={o:new D(z,q,0),q:rt,m:1};hc(n,ft,-.5,[[-.6,13.6],[6.8,19.6],[6.8,24.2],[-.6,22.8]],1,l),hc(n,ft,-.55,[[.2,14],[6.2,18.9],[6.2,19.9],[.2,15.4]],1.1,d),hc(n,ft,-.6,[[6,19.3],[7.2,19.5],[7.2,24.4],[6,24.1]],1.2,u),hc(n,ft,-.55,[[-.2,22.2],[6,23.5],[6,24.1],[-.2,22.9]],1.1,u),t&&Zl(n,ft,2.6,.5,20,1,2,1,{color:"BLACK"})}const T=[],A=[],b=[],E=Yn-1.5;for(const H of[1,-1]){const k=t?new ue({studScale:$l,detail:i,seed:5200+H,studSegments:e}):n,z=(V,Ct)=>{const _t=(Yn-Ct)/(Yn-Ln),Mt=1-(1-jl)*_t,[xt,Gt]=pc[V];return[H*(Ko+xt*Mt),Gt*Mt,Ct]},q=V=>{const Ct=(Yn-V)/(Yn-Ln),_t=1-(1-jl)*Ct;return[H*(Ko+1.6*_t),0,V]},J=[d,l,l,l,d,l];for(let V=0;V<pc.length;V++){const Ct=(V+1)%pc.length,_t=[z(V,Yn),z(Ct,Yn),z(Ct,Ln),z(V,Ln)],Mt=uv(_t),xt=q(Mt[2]),Gt=[Mt[0]*2-xt[0],Mt[1]*2-xt[1],Mt[2]];fc(k,_t,Gt,1.5,J[V])}const j=[[Yn-2,3.4],[2.8,-5.6],[-6.2,-13.4],[-14,Ln+.5]],rt=V=>[H*40,0,V];for(let V=0;V<j.length;V++){const[Ct,_t]=j[V],Mt=[Fs(z(2,Ct),z(3,Ct),.1),Fs(z(2,_t),z(3,_t),.1),Fs(z(2,_t),z(3,_t),.9),Fs(z(2,Ct),z(3,Ct),.9)];fc(k,Mt,rt((Ct+_t)/2),1,V===0?d:f,Ye)}Ql(k,z(1,Yn-.5),z(1,Ln+.1),.16,u,t?8:5),Ql(k,z(4,Yn-.5),z(4,Ln+.1),.16,u,t?8:5);{const V=Yn-2.5,Ct=Ln+.6,_t=.24,Mt=H*Ko;fc(k,[[Mt,-_t,V],[Mt,_t,V],[Mt,_t,Ct],[Mt,-_t,Ct]],[0,0,(V+Ct)/2],.5,r,.05)}const ft=pc.map((V,Ct)=>z(Ct,Ln));fc(k,ft,[H*(Ko+.8),0,Ln-5],1.5,f);const vt=H*(Ko+.8*jl*2);k.addTaperedWedge(vt,-1.25/Ye,Ln-.8,1.5,1.2,2.5/Ye,2.2/Ye,1.8,{color:"GUNMETAL",yFrontOffsetPlates:.15/Ye});for(const V of[mc,-mc]){const Ct=V/Ye,_t=Ln-1.6-Vr;k.addBar(vt,Ct,Vr+_t/2,_t,.26,{color:"DARK_BLUISH_GRAY",segments:t?10:6}),k.addBar(vt,Ct,Vr+.4,.8,.36,{color:"GUNMETAL",segments:t?10:6}),t&&k.addBar(vt,Ct,Ln-2.4,.3,.34,{color:"DARK_RED",segments:10}),b.push({side:H,pos:k.toLocalPos(vt,Ct,Vr-.2)})}if(t){const V=lu(z(1,Yn),z(1,Ln),z(2,Yn),[H*30,30,0]);for(const pt of[6,-2]){const[ut,ht]=Mc(V,Fs(z(1,pt),z(2,pt),.5));Zl(k,V,ut,0,ht,4,1,1,{color:"BLACK"})}for(const pt of[mc,-mc])for(let ut=0;ut<3;ut++)k.addBar(vt,pt/Ye,Vr+1.3+ut*.5,.2,.33,{color:"GUNMETAL",segments:10});const Ct=z(2,Yn),_t=z(2,Ln),Mt=z(3,Ln),xt=[H*40,0,0],Gt=lu(Ct,_t,Mt,xt),[Rt,W]=Mc(Gt,Fs(Fs(z(2,4),z(3,4),.5),z(2,4),0));Zl(k,Gt,Rt+1,1,W-.6,3,1,1,{color:"BLACK"});const[B,nt]=Mc(Gt,Fs(z(2,-9),z(3,-9),.5)),[Q,tt,$]=Oc(Gt,B,1,nt);k.addGrille(Q,tt,$,2.4,.9,{color:"DARK_BLUISH_GRAY",rot:zc(Gt)})}if(!t)continue;const dt=k.build(`TalonProng_${H>0?"R":"L"}`),lt=new Xe;lt.name=`TalonProngPivot_${H>0?"R":"L"}`;const gt=k.toLocalPos(H*(Ko+1.6),0,E);lt.position.copy(gt),dt.group.position.copy(gt).negate(),lt.add(dt.group),T.push(lt),A.push(...k.getPartBoxes())}const y=n.build("BrickTalon"),v=y.group;for(const H of T)v.add(H);const C=wi([...n.getPartBoxes(),...A],.28*$l);C.connected||console.warn(`[Talon] connectivity: ${C.detachedCount} detached parts in ${C.componentCount} groups`),v.updateMatrixWorld(!0);const N=new cn().setFromObject(v).getBoundingSphere(new Ci),R=Number((N.radius+N.center.length()).toFixed(2)),L=b.map(H=>H.pos.clone()),F=H=>T[H>0?0:1];let Y=0;return{id:"talon",root:v,muzzles:L,torpedoMuzzles:[n.toLocalPos(-2.4,S,Gs-1.4),n.toLocalPos(2.4,S,Gs-1.4)],engineMeshes:y.engineMeshes,cockpitOffset:n.toLocalPos(0,_+2.4,8.8),boundingRadius:R,brickColors:[1777960,4079682,7474703,7106152],updateAnimation:(H,k,z)=>{const q=z?.throttle??.55,J=z?.boosting?1.5:1,j=1+Math.sin(k*19)*.05;a.emissiveIntensity=Ch*(.72+q*.5)*J*j;const rt=z?.combatMode?1:0;if(Y+=(rt-Y)*Math.min(1,H*4),T.length===2)for(const vt of[1,-1])F(vt).rotation.y=-vt*dv*Y;for(let vt=0;vt<b.length&&T.length===2;vt++){const dt=b[vt],lt=F(dt.side);L[vt].copy(dt.pos).sub(lt.position).applyAxisAngle(new D(0,1,0),lt.rotation.y).add(lt.position)}const ft=.5+.5*Math.sin(k*2.1);s.emissiveIntensity=Rh*(.55+.45*ft+.35*Y),o.emissiveIntensity=bh*(.5+.5*(.5+.5*Math.sin(k*2.1-1.3)))},dispose:()=>{v.traverse(H=>{H instanceof ve&&H.geometry.dispose()}),s.dispose(),o.dispose(),a.dispose()}}}const wh=new Map;function Lh(i,t){switch(i){case"marlin":return k2(t);case"kestrel":return N2(t);case"dart":return b2(t);case"anvil":return S2(t);case"halberd":return P2(t);case"shrike":return sv(t);case"talon":return hv(t);case"revenant":return j2(t);case"breaker":return q2(t);case"stinger":return lv(t)}}function fv(i){const t=i.root.clone(!0),e=[];return t.traverse(n=>{n instanceof ve&&n.name.includes("|eng")&&e.push(n)}),{id:i.id,root:t,muzzles:i.muzzles.map(n=>n.clone()),torpedoMuzzles:i.torpedoMuzzles.map(n=>n.clone()),engineMeshes:e,cockpitOffset:i.cockpitOffset.clone(),boundingRadius:i.boundingRadius,brickColors:[...i.brickColors],dispose:()=>{t.clear()}}}function Nx(i,t={}){if((t.detail??"hero")==="ai"){let n=wh.get(i);return n||(n=Lh(i,"ai"),wh.set(i,n)),fv(n)}return Lh(i,"hero")}const zn=26,Ei=[300,262,224,186,148,112,78,48],na=[26,84,128,172,215,257,297,334,368],ks=[{y0:368,y1:382,hw:34},{y0:382,y1:396,hw:26}],Ph=420,uo=34,Lc=52,Hs=12,Iu=[90,150,210,270],Ws=170,dr=34,Gi=22,pv=46,mv=30,is=62,Jl=38,Pc=42,hr=1.2,Du=.42,X={BLACK:new zt("#1B1D22"),DBG:new zt("#6C6E68"),LBG:new zt("#A0A5A9"),DGRAY:new zt("#54595C"),RED:new zt("#8B1D1B"),GUN:new zt("#3E4042"),SILVER:new zt("#8D9196"),E_ORANGE:new zt(1,1,1),E_RED:new zt(1,.42,.36),E_GOLD:new zt(1,1.8,3.2)},ia=new Re().setFromAxisAngle(new D(0,0,1),Math.PI),Uu=new Re().setFromAxisAngle(new D(0,1,0),Math.PI),wf=new Re().setFromAxisAngle(new D(0,1,0),Math.PI/2),gv=new Re().setFromAxisAngle(new D(0,1,0),-Math.PI/2),po=new Re().setFromAxisAngle(new D(1,0,0),Math.PI/2),_v=new Re().setFromAxisAngle(new D(0,0,1),-Math.PI/2),Lf=[null,wf,Uu,gv];function Os(i){let t=i>>>0;return()=>{t=t+1831565813>>>0;let e=t;return e=Math.imul(e^e>>>15,e|1),e^=e+Math.imul(e^e>>>7,e|61),((e^e>>>14)>>>0)/4294967296}}function Ih(i,t,e){return i<t?t:i>e?e:i}function ki(i,t,e){const n=Math.max(1,Math.round((t-i)/e)),s=(t-i)/n,o=[];for(let a=0;a<n;a++)o.push([i+a*s,i+(a+1)*s]);return o}function vv(i,t,e){if(e<=0)return[[i,t]];const n=[];return Math.min(t,-e)-i>2&&n.push([i,Math.min(t,-e)]),t-Math.max(i,e)>2&&n.push([Math.max(i,e),t]),n}function zs(i,t=0){const e=new ne,n=.5,s=1-t,o=n-t,a=.6,r=.97;return i&&e.pushQuad(-n,0,-n,n,0,-n,n,0,n,-n,0,n,.55,.55,.55),e.pushGradQuad(-n,0,n,n,0,n,n,s,n,-n,s,n,a,r),e.pushGradQuad(n,0,-n,-n,0,-n,-n,s,-n,n,s,-n,a,r),e.pushGradQuad(n,0,n,n,0,-n,n,s,-n,n,s,n,a,r),e.pushGradQuad(-n,0,-n,-n,0,n,-n,s,n,-n,s,-n,a,r),e.pushQuad(-o,1,o,o,1,o,o,1,-o,-o,1,-o,1,1,1),t>0&&(e.pushQuad(-n,s,n,n,s,n,o,1,o,-o,1,o,1,1,1),e.pushQuad(n,s,-n,-n,s,-n,-o,1,-o,o,1,-o,1,1,1),e.pushQuad(n,s,n,n,s,-n,o,1,-o,o,1,o,1,1,1),e.pushQuad(-n,s,-n,-n,s,n,-o,1,o,-o,1,-o,1,1,1)),e.toBufferGeometry(!0)}function xv(i){const t=new ne,e=.5,n=.55,s=1,o=[];for(let a=0;a<i;a++){const r=a/i*Math.PI*2;o.push([Math.cos(r),-Math.sin(r)])}for(let a=0;a<i;a++){const[r,c]=o[a],[l,u]=o[(a+1)%i],d=e*r,f=e*c,h=e*l,p=e*u;t.positions.push(d,-.05,f,h,-.05,p,h,1,p,d,-.05,f,h,1,p,d,1,f),t.normals.push(r,0,c,l,0,u,l,0,u,r,0,c,l,0,u,r,0,c),t.uvs.push(0,0,1,0,1,1,0,0,1,1,0,1),t.colors.push(n,n,n,n,n,n,s,s,s,n,n,n,s,s,s,s,s,s)}for(let a=1;a<i-1;a++){const[r,c]=o[0],[l,u]=o[a],[d,f]=o[a+1];t.pushTri(e*r,1,e*c,e*l,1,e*u,e*d,1,e*f,1,1,1,0,0,1,0,1,1,0,1,0,0,1,0,0,1,0)}return t.toBufferGeometry(!0)}function Dh(i){const t=new ne;return ys(t,.5,.5,1,i,1,!0,!1),t.toBufferGeometry(!0)}function Mv(){const i=new ne;return xf(i,1,1,1,!1,1,.22),i.toBufferGeometry(!0)}function Sv(){const i=new ne;return bu(i,.5,1,8,2,1,!1),i.toBufferGeometry(!0)}function yv(){const i=new ne;return i.pushQuad(-.5,0,0,.5,0,0,.5,1,0,-.5,1,0,1,1,1),i.toBufferGeometry(!0)}const fr=`
varying vec3 vStationPos;
varying vec3 vCoreView;
uniform float uTime;
uniform float uCK;
uniform vec3 uCoreColor;
uniform float uCoreI;
uniform float uCoreR;
`,Bu=`
#include <project_vertex>
{
  vec4 cSP = vec4( transformed, 1.0 );
  #ifdef USE_INSTANCING
    cSP = instanceMatrix * cSP;
  #endif
  vStationPos = cSP.xyz;
  vCoreView = ( modelViewMatrix * vec4( 0.0, 0.0, 0.0, 1.0 ) ).xyz;
}
`,Tv=`
{
  float cAy = abs( vStationPos.y );
  float cM = max( abs( vStationPos.x ), abs( vStationPos.z ) );
  float cSeam = ( 1.0 - step( 26.75 * uCK, cAy ) ) * ( 1.0 - step( 303.0 * uCK, cM ) );
  float cCh = ( 1.0 - step( 66.0 * uCK, cM ) ) * ( 1.0 - step( 62.0 * uCK, cAy ) );
  float cMask = max( cSeam, cCh );
  float cEdge = 300.0 * uCK - cM;
  float cSun = mix( 1.0, 0.06, smoothstep( 0.0, 76.0 * uCK, cEdge ) );
  float cOcc = mix( 1.0, cSun, cMask );
  float cAmb = mix( 1.0, max( cSun, 0.13 ), cMask );
  reflectedLight.directDiffuse *= cOcc;
  reflectedLight.directSpecular *= cOcc;
  reflectedLight.indirectDiffuse *= cAmb;
  reflectedLight.indirectSpecular *= cAmb;
  vec3 cLv = vCoreView + vViewPosition;
  float cD = length( cLv );
  vec3 cL = cLv / max( cD, 1e-3 );
  float cNdl = max( dot( normal, cL ), 0.0 );
  float cAtt = uCoreI / ( 1.0 + ( cD * cD ) / ( uCoreR * uCoreR ) ) * cMask;
  vec3 cRad = uCoreColor * cAtt;
  reflectedLight.directDiffuse += cRad * cNdl * material.diffuseColor;
  vec3 cH = normalize( cL + geometryViewDir );
  // Sheen: a broad, Fresnel-boosted highlight so the lane floor and ceiling mirror the core.
  float cSp = pow( max( dot( normal, cH ), 0.0 ), 12.0 );
  float cFr = pow( 1.0 - max( dot( normal, geometryViewDir ), 0.0 ), 4.0 );
  reflectedLight.directSpecular += cRad * cSp * smoothstep( 0.0, 0.06, cNdl ) * ( material.specularColor * 3.0 * cNdl + 0.04 + 0.55 * cFr );
}
#include <aomap_fragment>
`;function Nu(i,t){i.uniforms.uTime=t.uTime,i.uniforms.uCK=t.uCK,i.uniforms.uCoreColor=t.uCoreColor,i.uniforms.uCoreI=t.uCoreI,i.uniforms.uCoreR=t.uCoreR}function Uh(i,t,e){i.customProgramCacheKey=()=>e,i.onBeforeCompile=n=>{Nu(n,t),n.vertexShader=n.vertexShader.replace("#include <common>",`#include <common>
${fr}`).replace("#include <project_vertex>",Bu),n.fragmentShader=n.fragmentShader.replace("#include <common>",`#include <common>
${fr}`).replace("#include <aomap_fragment>",Tv)}}function Ev(i,t,e){i.customProgramCacheKey=()=>e,i.onBeforeCompile=n=>{Nu(n,t),n.vertexShader=n.vertexShader.replace("#include <common>",`#include <common>
${fr}
varying float vEmber;`).replace("#include <project_vertex>",`${Bu}
        {
          #ifdef USE_INSTANCING
            vec3 eP = instanceMatrix[3].xyz;
          #else
            vec3 eP = position;
          #endif
          float eH = fract( sin( dot( floor( eP * 4.0 ), vec3( 12.9898, 78.233, 37.719 ) ) ) * 43758.5453 );
          float eSlow = 0.5 + 0.5 * sin( uTime * ( 0.22 + eH * 0.6 ) + eH * 47.0 );
          float eFl = 0.9 + 0.1 * sin( uTime * ( 2.5 + eH * 4.0 ) + eH * 11.0 );
          vEmber = mix( 0.5, 1.05, eSlow ) * eFl;
        }`),n.fragmentShader=n.fragmentShader.replace("#include <common>",`#include <common>
${fr}
varying float vEmber;`).replace("#include <emissivemap_fragment>",`#include <emissivemap_fragment>
totalEmissiveRadiance *= vColor.rgb * vEmber;`)}}function Av(i,t,e){i.customProgramCacheKey=()=>e,i.onBeforeCompile=n=>{Nu(n,t),n.vertexShader=n.vertexShader.replace("#include <common>",`#include <common>
${fr}`).replace("#include <project_vertex>",Bu),n.fragmentShader=n.fragmentShader.replace("#include <common>",`#include <common>
${fr}`).replace("#include <emissivemap_fragment>",`#include <emissivemap_fragment>
        {
          float sR = max( abs( vStationPos.x ), abs( vStationPos.z ) ) / uCK;
          float sPh = fract( sR / 46.0 + uTime * 1.6 );
          float sPulse = exp( -pow( ( sPh - 0.5 ) * 5.5, 2.0 ) );
          float sNear = 0.6 + 0.6 * exp( -sR / 150.0 );
          totalEmissiveRadiance *= vColor.rgb * ( 0.34 + 1.45 * sPulse ) * sNear;
        }`)}}const gc=new Nt,tu=new Nt;class Rv{batches=new Map;parts=[];capture=null;define(t,e,n,s){n.computeBoundingBox(),this.batches.set(t,{name:e,geo:n,mat:s,bounds:n.boundingBox.clone(),m:[],c:[],count:0,mesh:null})}add(t,e,n,s,o,a,r,c,l,u=1,d=null){return a>.01&&r>.01&&c>1e-4?(gc.copy(e).multiply(tu.makeTranslation(n,s,o)),d&&gc.multiply(tu.makeRotationFromQuaternion(d)),gc.multiply(tu.makeScale(a,r,c)),this.addMatrix(t,gc,l,u)):-1}addMatrix(t,e,n,s=1){const o=this.batches.get(t);if(!o)throw new Error(`citadel: unknown batch ${t}`);const a=e.elements;for(let r=0;r<16;r++)o.m.push(a[r]);return o.c.push(n.r*s,n.g*s,n.b*s),this.recordBox(o.bounds,e),this.capture&&this.capture.push([t,o.count]),o.count++}recordBox(t,e){const n=e.elements;let s=1/0,o=1/0,a=1/0,r=-1/0,c=-1/0,l=-1/0;for(let u=0;u<8;u++){const d=u&1?t.max.x:t.min.x,f=u&2?t.max.y:t.min.y,h=u&4?t.max.z:t.min.z,p=n[0]*d+n[4]*f+n[8]*h+n[12],_=n[1]*d+n[5]*f+n[9]*h+n[13],m=n[2]*d+n[6]*f+n[10]*h+n[14];p<s&&(s=p),_<o&&(o=_),m<a&&(a=m),p>r&&(r=p),_>c&&(c=_),m>l&&(l=m)}this.parts.push(s,o,a,r,c,l)}recordWorldBox(t){this.parts.push(t.min.x,t.min.y,t.min.z,t.max.x,t.max.y,t.max.z)}}function bv(i,t,e){const n=i.length/6,s=new Int32Array(n);for(let f=0;f<n;f++)s[f]=f;const o=f=>{for(;s[f]!==f;)s[f]=s[s[f]],f=s[f];return f},a=new Map,r=(f,h,p)=>((f+256)*512+(h+256))*512+(p+256);for(let f=0;f<n;f++){const h=f*6,p=i[h]-t,_=i[h+1]-t,m=i[h+2]-t,g=i[h+3]+t,S=i[h+4]+t,x=i[h+5]+t,M=Math.floor(p/e),I=Math.floor(g/e),P=Math.floor(_/e),U=Math.floor(S/e),w=Math.floor(m/e),T=Math.floor(x/e);for(let A=M;A<=I;A++)for(let b=P;b<=U;b++)for(let E=w;E<=T;E++){const y=r(A,b,E);let v=a.get(y);v||(v=[],a.set(y,v));for(const C of v){const G=o(f),N=o(C);if(G===N)continue;const R=C*6;p<=i[R+3]+t&&g>=i[R]-t&&_<=i[R+4]+t&&S>=i[R+1]-t&&m<=i[R+5]+t&&x>=i[R+2]-t&&(s[G]=N)}v.push(f)}}const c=new Map;for(let f=0;f<n;f++){const h=o(f);c.set(h,(c.get(h)??0)+1)}let l=-1,u=-1;for(const[f,h]of c)h>u&&(u=h,l=f);const d=[];for(let f=0;f<n;f++)o(f)!==l&&d.push(f);return{components:c.size,detached:d}}function Cv(i){const t=[[],[]];for(let e=0;e<2;e++)for(let n=0;n<4;n++){const s=new Nt().makeScale(i,i,i);s.multiply(new Nt().makeRotationY(n*Math.PI/2)),e&&s.multiply(new Nt().makeRotationZ(Math.PI)),t[e].push(s)}return t}function Pt(i,t=.12){return 1-t*.5+i.rng()*t}function Xt(i,t,e,n,s,o,a,r,c,l,u=1,d=!1){return s-n<.02||a-o<.02||c-r<.02?-1:d?i.kit.add(t,e,(n+s)/2,a,(r+c)/2,s-n,a-o,c-r,l,u,ia):i.kit.add(t,e,(n+s)/2,o,(r+c)/2,s-n,a-o,c-r,l,u)}function gn(i,t,e,n,s,o,a,r,c,l,u,d,f,h,p=1){if(c-r<.02||u-l<.02||f-d<.02)return-1;const _=(r+c)/2;let m=0,g=0;return a===0?(m=n+_,g=s+o+d):a===2?(m=n-_,g=s-o-d):a===1?(m=n+o+d,g=s-_):(m=n-o-d,g=s+_),i.kit.add(wv[t]??t,e,m,(l+u)/2,g,c-r,f-d,u-l,h,p,Lv[a])}const wv={boxC:"box",mbox:"mboxO"},Lv=Lf.map(i=>i?i.clone().multiply(po):po.clone());function Ce(i,t,e,n,s,o,a,r,c,l,u=1){return gn(i,t,e,0,0,0,0,n,s,o,a,r,c,l,u)}function pr(i,t,e,n,s,o,a,r,c,l,u,d,f,h=1){let p=0,_=0;return a===0?(p=n+r,_=s+o+l):a===2?(p=n-r,_=s-o-l):a===1?(p=n+o+l,_=s-r):(p=n-o-l,_=s+r),i.kit.add(t,e,p,c,_,u,d,1,f,h,Lf[a])}function ca(i,t,e,n,s,o,a,r,c=!1){const l=Math.floor((n-e)/2+.01),u=Math.floor((o-s)/2+.01);if(l<1||u<1||i.studs<l*u)return;i.studs-=l*u;const d=(e+n)/2-(l-1),f=(s+o)/2-(u-1);for(let h=0;h<l;h++)for(let p=0;p<u;p++)i.kit.add("stud",t,d+h*2,a,f+p*2,hr,Du,hr,r,1,c?ia:null)}const Yr=["boxC",X.BLACK],Xo=["boxC",X.DBG],uu=["boxC",X.DGRAY],eu=["mbox",X.GUN],Pv=["boxC",X.LBG],Iv=["boxC",X.RED];function Dv(i,t){const e=i();return t?e<.32?{dom:eu,sec:Yr}:e<.62?{dom:Yr,sec:Xo}:e<.9?{dom:Xo,sec:eu}:{dom:uu,sec:Yr}:e<.4?{dom:Xo,sec:Yr}:e<.64?{dom:Yr,sec:Xo}:e<.84?{dom:eu,sec:Xo}:{dom:uu,sec:Xo}}function Uv(i,t,e){const n=i();return n<.62?e.dom:n<.9?e.sec:n<.96?t?uu:Pv:Iv}function Bv(i,t,e){const n=i();return e?n<.55?["box",X.BLACK]:n<.85?["box",X.DGRAY]:["mbox",X.GUN]:n<.78?["box",X.DBG]:n<(t?.82:.86)?["box",X.LBG]:n<.94?["box",X.DGRAY]:["mbox",X.GUN]}function Ic(i){const t=i();return t<.4?X.DBG:t<.54?X.LBG:t<.74?X.BLACK:t<.9?X.DGRAY:X.RED}function Nv(i){const t=i();return t<.38?["box",X.DBG]:t<.66?["box",X.BLACK]:t<.82?["box",X.DGRAY]:t<.93?["mbox",X.GUN]:["box",X.LBG]}function Fu(i){const t=i();return t<.1?[X.E_RED,.9+i()*.3]:t<.2?[X.E_GOLD,.6+i()*.3]:[X.E_ORANGE,.6+i()*.55]}function Fv(i,t,e){const n=t-i,s=l=>Math.max(.8,Math.round(l/.8)*.8),o=[];let a=i;const r=l=>{o.push({k:"P",y0:a,y1:a+l}),a+=l},c=(l,u="W")=>{o.push({k:u,y0:a,y1:a+l}),a+=l};return n<14?(r(s((n-4.8)/2)),c(4.8)):e?n>=34?(r(s(n*.2)),c(8,"W2"),r(s(n*.26)),c(5.6)):(r(s(n*.28)),c(8,"W2")):n>=34?(r(s(n*.27)),c(5.6),r(s(n*.22)),c(5.6)):(r(s(n*.4)),c(5.6)),t-a>.4&&o.push({k:"P",y0:a,y1:t}),o}function Gv(i,t,e,n,s,o,a,r,c){const{rng:l}=i,u=a-.6,d=n-e;if(d<1.5||o-s<1.2)return;const f=d>24?1+Math.floor(l()*3):d>10?1+Math.floor(l()*2):1,h=[];for(let m=0;m<f;m++)h.push(.6+l());const p=h.reduce((m,g)=>m+g,0);let _=e;for(let m=0;m<f;m++){const g=_,S=m===f-1?n:_+d*h[m]/p;_=S;const x=g+.2,M=S-.2,I=s+.2,P=o-.2;if(M-x<.8)continue;const U=l();if(U<.1&&P-I>3){const w=r?"mbox":"boxC",T=r?X.GUN:X.DBG;for(let A=I;A+.8<=P+.01;A+=1.6)Ce(i,w,t,x,M,A,A+.8,u,a+1,T,Pt(i))}else if(U<.135&&M-x<=14&&P-I<=10&&i.studs>200){const w=l()<.3?X.LBG:X.DBG;Ce(i,"boxC",t,x,M,I,P,u,a+.8,w,Pt(i));const T=Math.floor((M-x)/2),A=Math.floor((P-I)/2);if(T>=1&&A>=1){i.studs-=T*A;const b=(x+M)/2-(T-1),E=(I+P)/2-(A-1);for(let y=0;y<T;y++)for(let v=0;v<A;v++)i.kit.add("stud",t,b+y*2,E+v*2,a+.8,hr,Du,hr,w,1,po)}}else{const w=[.8,1.2,1.6][Math.floor(l()*3)],T=Uv(l,r,c);if(Ce(i,T[0],t,x,M,I,P,u,a+w,T[1],Pt(i,.08)),l()<.16&&M-x>5&&P-I>4){const[A,b]=T===c.dom?c.sec:c.dom;Ce(i,A,t,x+1.2,M-1.2,I+1.2,P-1.2,a+w-.2,a+w+.6,b,Pt(i))}}}}function Ov(i,t,e,n,s,o,a,r){const c=a-.6;Ce(i,"boxC",t,e,n,s,s+.8,c,a+1.2,X.LBG,Pt(i)),Ce(i,"boxC",t,e,n,o-.8,o,c,a+.8,X.DBG,Pt(i));const l=3.2;(r?[s+1.6,s+4.4]:[s+.8+(o-s-1.6-1.6)/2]).forEach((d,f)=>{const h=r&&f===1?l/2:0,p=Math.floor((n-e-1.2-h)/l);if(p<1)return;const _=e+(n-e-(p-1)*l)/2;let m=0;for(let g=0;g<p;g++){if(m>0){m--;continue}if(i.rng()<.05){m=2+Math.floor(i.rng()*5);continue}const[S,x]=Fu(i.rng);i.kit.add("win",t,_+g*l,d,a+.4,1.6,1.6,1,S,x)}})}function Bh(i,t,e,n,s,o,a,r=!1){const{kit:c}=i,l=i.fr[t?1:0][e],u=t,d=s-.6;if(n===0){for(const[M,I]of ki(-s,s,16))Ce(i,"boxC",l,M+.1,I-.1,o,o+2.4,d,s+1.4,X.RED,Pt(i,.16));for(const[M,I]of ki(-s,s,24))Ce(i,"boxC",l,M+.1,I-.1,o+2.4,o+3.2,d,s+1,u?X.DBG:X.LBG,Pt(i))}else{const M=u?X.DBG:X.LBG;for(const[I,P]of ki(-s,s+3.2,r?8:16))c.add("slope",l,(I+P)/2,o,s+1.6,P-I-.2,3.2,3.2,M,Pt(i),Uu)}for(const[M,I]of ki(-s,s,r?8:16))Ce(i,"boxC",l,M+.1,I-.1,a-(r?3.2:4),a-.8,d,s+1.6,X.RED,Pt(i,.1));for(const[M,I]of ki(-s,s,r?12:24))Ce(i,"boxC",l,M+.1,I-.1,a-.8,a,d,s+2,u?X.DBG:X.LBG,Pt(i));const f=o+3.2,h=a-(r?3.2:4),p=Fv(f,h,u),_=r?13:u?46:36,m=Math.max(2,Math.round(2*s/_)),g=2*s/m,S=r?4.6:6.8,x=r?0:n===0?19:zv;for(let M=0;M<m;M++){const I=-s+M*g,P=I+g;if(M<m-1&&!(x&&Math.abs(P)<x+2)&&(Ce(i,u?"mbox":"boxC",l,P-1.6,P+1.6,f,h,d,s+2.2,u?X.GUN:X.DBG,Pt(i)),u&&!r)){const b=(f+h)/2;c.add("win",l,P,b-5,s+2.6,.8,3.2,1,X.E_RED,1),c.add("win",l,P,b+1.8,s+2.6,.8,3.2,1,X.E_RED,1)}const U=I+(M===0?S:1.8),w=P-(M===m-1?S:1.8),T=Dv(i.rng,u);for(const[A,b]of vv(U,w,x))for(const E of p)E.k==="P"?Gv(i,l,A,b,E.y0,E.y1,s,u,T):Ov(i,l,A,b,E.y0,E.y1,s,E.k==="W2")}}const du=8,zv=10;function Hv(i,t,e,n,s,o,a){const r=i.fr[t?1:0][e],c=n-.6,l=du,u=o+3.2,d=a-4;Ce(i,t?"mbox":"boxC",r,-l,l,u,d,c,n+3.2,t?X.GUN:X.DBG,Pt(i,.06));for(const f of[-1,1]){const[h,p]=f>0?[l,l+1.6]:[-l-1.6,-l];Ce(i,"boxC",r,h,p,u,d,c,n+3.6,t?X.DBG:X.LBG,Pt(i,.06))}Ce(i,"strip",r,-.8,.8,u+1.6,d-1.6,n+3.2,n+3.6,t?X.E_RED:X.E_ORANGE,.9);for(let f=u+2.4;f+1.6<d-1.6;f+=4)for(const h of[-4.4,4.4])i.kit.add("win",r,h,f,n+3.55,1.6,1.6,1,X.E_ORANGE,.75);Ce(i,"boxC",r,-l-2.4,l+2.4,d,a-1,c,n+3.8,X.RED,Pt(i,.06)),Xt(i,"box",r,-l,l,a,a+3.6,s-.6,n+.4,t?X.GUN:X.DBG,Pt(i,.06)),Xt(i,"box",r,-l+1.6,l-1.6,a+3.6,a+4.4,s-.6,n-.8,t?X.DBG:X.LBG,Pt(i,.06))}function Nh(i,t,e,n,s,o,a){const r=i.fr[t?1:0][e],c=a?4.4:6.4,l=a?1.6:2.4;if(Ce(i,"boxC",r,n-c,n+l,s,o,n-c,n+l,X.LBG,Pt(i)),Ce(i,"boxC",r,n-c-.4,n+l+.4,o-3.6,o-1.2,n-c-.4,n+l+.4,X.RED,Pt(i)),a)return;const u=(s+o)/2;for(let d=-1;d<=1;d++){const f=u-1.6+d*6;i.kit.add("win",r,n-c/2+l/2,f,n+l+.35,.8,3.2,1,X.E_ORANGE,.9),i.kit.add("win",r,n+l+.35,f,n-c/2+l/2,.8,3.2,1,X.E_ORANGE,.9,wf)}Xt(i,"box",r,n-10,n+.4,o,o+3.2,n-10,n+.4,X.DBG,Pt(i)),Xt(i,"box",r,n-8.4,n-1.2,o+3.2,o+5.6,n-8.4,n-1.2,X.LBG,Pt(i)),Xt(i,"box",r,n-6.8,n-2.8,o+5.6,o+7.2,n-6.8,n-2.8,X.RED,Pt(i)),i.kit.add("ebox",r,n-4.8,o+7.2,n-4.8,1.2,1.2,1.2,X.E_RED,1.1)}const nr=[2.4,3.2,4,4.8,6.4,8];function kv(i,t,e,n,s,o,a,r,c,l){const{rng:u,kit:d}=i,f=3+Math.floor(u()*4),h=l?7.2:5.6;for(let p=0;p<f;p++){const _=nr[Math.floor(u()*nr.length)],m=Math.min(nr[Math.floor(u()*nr.length)],c-r-1);if(m<2)continue;const g=Ih(e+(u()-.5)*16,o+_/2+.5,a-_/2-.5),S=Ih(n+(u()-.5)*8,r+m/2+.5,c-m/2-.5),x=.8*(1+Math.floor(u()*(h/.8))),M=Ic(u),I=u();if(I<.14){const P=Math.min(_,m);d.add("cyl",t,g,s,S,P,x,P,M===X.RED?X.DBG:M,Pt(i)),u()<.5&&d.add("dome",t,g,s+x,S,P*.8,P*.3,P*.8,X.LBG,Pt(i))}else if(I<.2){const P=Math.min(_,m);d.add("dome",t,g,s,S,P,P*.55,P,X.LBG,Pt(i))}else{d.add("bev",t,g,s,S,_-.2,x,m-.2,M,Pt(i));const P=u();if(P<.4&&_>2.5&&m>2.5){const U=.8*(1+Math.floor(u()*3));d.add("bev",t,g+(u()-.5)*_*.3,s+x,S+(u()-.5)*m*.3,_*.55,U,m*.55,Ic(u),Pt(i))}else P<.62&&ca(i,t,g-_/2,g+_/2,S-m/2,S+m/2,s+x,M)}}}function Vv(i,t,e,n,s,o,a){const{kit:r,rng:c}=i,l=i.fr[t?1:0][e],u=s+3.6,d=n-3.6,f=t?X.DBG:X.LBG;for(const[g,S]of ki(-(n-3.4),n,12))Xt(i,"box",l,g+.1,S-.1,o,o+1.2,n-3.4,n+.4,f,Pt(i)),!t&&c()<.42&&i.studs>400&&ca(i,l,g+.1,S-.1,n-2.6,n-.4,o+1.2,f);if(d-u<1)return;const h=d-u,p=h>22?2:1;for(let g=0;g<p;g++){const S=u+h*g/p,x=u+h*(g+1)/p;let M=-u;for(;M<d-.5;){let I=12+Math.floor(c()*8)*2;d-(M+I)<6&&(I=d-M);const[P,U]=Bv(c,t,p===2&&g===0);Xt(i,P,l,M+.15,M+I-.15,o,o+.8,S+.15,x-.15,U,Pt(i,.08)),M+=I}}const _=o+.8,m=(n+s)/2-3;if(h>5){const g=u+d,S=Math.max(1,Math.round(g/44));for(let x=0;x<S;x++){const M=-u+(x+.2+c()*.6)*g/S,I=u+h*(.3+c()*.4);a.turret&&Math.abs(M-m)<16&&Math.abs(I-m)<16||M>n-16||Math.abs(M)<du+14||kv(i,l,M,I,_,-u,d,u,d,t)}}if(a.antennas&&h>6){const g=1+(c()<.4?1:0);for(let S=0;S<g;S++){const x=-u+6+c()*(u+d-22),M=u+2+c()*(h-4);if(a.turret&&Math.abs(x-m)<12&&Math.abs(M-m)<12||Math.abs(x)<du+4)continue;const I=(t?14:10)+c()*(t?18:16);r.add("box",l,x,_,M,2.4,1.6,2.4,X.DBG,Pt(i)),r.add("mcyl",l,x,_+1.6,M,.8,I,.8,X.SILVER,Pt(i)),r.add("mbox",l,x,_+1.6+I*.62,M,4.8,.4,.4,X.GUN,1),c()<.5&&r.add("mbox",l,x,_+1.6+I*.8,M,.4,.4,3.2,X.GUN,1),r.add("ebox",l,x,_+1.6+I,M,.9,.9,.9,X.E_RED,1.2)}}}const Pf=[1,4],If=[0,3];function hu(i,t,e,n,s,o,a,r){for(let c=0;c<4;c++){const l=i.fr[e?1:0][c];i.kit.add(t,l,(n-s)/2,o,(n+s)/2,n+s,a-o,n-s,r,1)}}function Fh(i,t){const e=t?If:Pf;for(let n=0;n<8;n++){const s=Ei[n],o=na[n],a=na[n+1],r=n<7?Ei[n+1]:ks[0].hw;n===0?hu(i,"boxC",t,s,is,o,a,X.BLACK):i.kit.add("box",i.fr[t?1:0][0],0,o,0,2*s,a-o,2*s,X.BLACK,1);for(let c=0;c<4;c++)Bh(i,t,c,n,s,o,a),n>0&&Hv(i,t,c,s,r,o,a),Nh(i,t,c,s,o,a,!1),Vv(i,t,c,s,r,a,{antennas:n>=1,turret:e.includes(n)})}for(let n=0;n<ks.length;n++){const{y0:s,y1:o,hw:a}=ks[n];i.kit.add("box",i.fr[t?1:0][0],0,s,0,2*a,o-s,2*a,n===0?X.BLACK:X.DBG,1);for(let r=0;r<4;r++)if(Bh(i,t,r,8+n,a,s,o,!0),Nh(i,t,r,a,s,o,!0),n===0){const c=i.fr[t?1:0][r];for(const[l,u]of ki(-(a-2.4),a,6))Xt(i,"box",c,l+.1,u-.1,o,o+.8,a-2.4,a+.2,t?X.DBG:X.LBG,Pt(i))}}}function Gh(i,t){const{kit:e,rng:n}=i,s=zn,o=s-.8,a=!t;for(let r=0;r<4;r++){const c=i.fr[t?1:0][r];for(let d=is;d<299;d+=24){const f=Math.min(d+24,300),h=d===is,p=h?d+.1:d+.7,_=f>=300?299.9:f-.7,m=_-p,g=S=>[p+m*S/3,p+m*(S+1)/3];if(!h)if(a){Xt(i,"box",c,-uo-4,uo+4,o-1.6,o,d-1.2,d+1.2,X.DBG,Pt(i),!0),Xt(i,"box",c,-uo+2,uo-2,o-2,o-1.6,d-.6,d+.6,X.LBG,Pt(i),!0);for(const S of[-1,1])Xt(i,"mbox",c,36*S-2.8,36*S+2.8,s-4,s,d-2,d+2,X.GUN,1,!0)}else{Xt(i,"box",c,-30,30,s-1.2,s,d-.6,d+.6,X.LBG,Pt(i,.06),!0);for(const S of[-6,6])Xt(i,"ebox",c,S-.8,S+.8,s-1.6,s-1.2,d-.4,d+.4,X.E_GOLD,.8,!0)}if(Xt(i,"box",c,-1,1,o,s,p,_,X.BLACK,1,!0),!a)for(let S=0;S<3;S++){const[x,M]=g(S);Xt(i,"strip",c,-.5,.5,o-.4,o,x+1.8,M-1.8,X.E_RED,.8,!0)}for(const S of[-1,1]){const x=(w,T)=>S>0?[w,T]:[-T,-w],M=n()<.22?X.DBG:X.LBG,I=(p+_)/2;for(const[w,T]of[[p,I-.12],[I+.12,_]]){const[A,b]=x(1.12,11.88);Xt(i,"box",c,A,b,o,s,w,T,M,Pt(i,.07),!0)}{const[w,T]=x(12,16);Xt(i,"box",c,w,T,s-.4,s,p,_,X.BLACK,1,!0);const[A,b]=x(13.4,14.6);for(let E=0;E<3;E++){const[y,v]=g(E);Xt(i,"strip",c,A,b,o,s-.4,y+1,v-1,X.E_ORANGE,1,!0)}}for(const[w,T]of[[16.2,22.9],[23.1,29.8]]){const[A,b]=x(w,T);for(let E=0;E<3;E++){const[y,v]=g(E),C=n(),[G,N]=C<.3?["mbox",X.GUN]:C<.65?["box",X.DBG]:C<.9?["box",X.BLACK]:["box",X.DGRAY];Xt(i,G,c,A,b,s-1,s,y+.1,v-.1,N,Pt(i,.08),!0);const R=n();if(!a&&R<.14)ca(i,c,A,b,y+.1,v-.1,s-1,N,!0);else if(R<.24)for(let L=y+.9;L+.6<v-.6;L+=1.4)Xt(i,"mboxO",c,A+.6,b-.6,s-1.6,s-1,L,L+.6,X.GUN,1,!0)}}{const[w,T]=x(30,34);Xt(i,"box",c,w,T,s-2,s,p,_,X.LBG,Pt(i,.06),!0)}const[P,U]=x(34,38);for(let w=0;w<3;w++){const[T,A]=g(w),b=(Math.round((d-is)/8)+w)%2===0;Xt(i,"box",c,P,U,s-3.2,s,T+.1,A-.1,b?X.RED:X.BLACK,Pt(i,.08),!0),b||pr(i,"win",c,0,(T+A)/2,-uo,S>0?3:1,0,s-3,.3,1.6,.8,X.E_GOLD,.9)}}}const l=[];let u=is+.1;for(const d of Iu)l.push([u,d-Hs-.4]),u=d+Hs+.4;l.push([u,299.9]);for(const d of[-1,1]){const f=(g,S)=>d>0?[g,S]:[-S,-g],[h,p]=f(Jl,Pc),[_,m]=f(Jl+.4,Pc-.4);for(const[g,S]of l){Xt(i,"box",c,h,p,s-5.6,s,g,S,X.DBG,Pt(i,.08),!0),Xt(i,"box",c,_,m,s-6.4,s-5.6,g+.4,S-.4,X.LBG,Pt(i,.06),!0);const x=Math.floor((S-g-2)/3.2),M=(g+S)/2-(x-1)*3.2/2;for(let I=0;I<x;I++){if(n()<.12)continue;const[P,U]=Fu(n);pr(i,"win",c,0,M+I*3.2,-Jl,d>0?3:1,0,s-4.8,.3,1.6,1.2,P,U*.9)}}}Yv(i,c,t)}}function Wv(i,t,e){if(i<is+e&&t<is+e)return!0;for(const n of Iu)if(Math.abs(i-Lc)<Hs+e&&Math.abs(t-n)<Hs+e||Math.abs(i-n)<Hs+e&&Math.abs(t-Lc)<Hs+e)return!0;return Math.abs(i-Ws)<dr+e&&Math.abs(t-Ws)<dr+e}function Yv(i,t,e){const{kit:n,rng:s}=i,o=zn,a=o-.8,r=!e,c=uo+4,l=(p,_,m,g,S,x)=>{for(let M=0;M<S;M++)for(let I=0;I<x;I++){const P=p+(_-p)*M/S,U=p+(_-p)*(M+1)/S,w=m+(g-m)*I/x,T=m+(g-m)*(I+1)/x,[A,b]=Nv(s);Xt(i,A,t,P+.15,U-.15,a,o,w+.15,T-.15,b,Pt(i),!0)}};l(c,300,is,300,13,12),l(is,300,c,is,12,2);for(const[p,_]of ki(c,300,16))Xt(i,"box",t,p+.1,_-.1,a-3.2,a,294,300,X.DBG,Pt(i),!0),pr(i,"win",t,0,0,300,0,(p+_)/2,a-2.4,.35,2.4,.8,X.E_GOLD,.8);for(const[p,_]of ki(c,294,16))Xt(i,"box",t,294,300,a-3.2,a,p+.1,_-.1,X.DBG,Pt(i),!0),pr(i,"win",t,0,0,300,1,-(p+_)/2,a-2.4,.35,2.4,.8,X.E_GOLD,.8);const u=1.4,d=a-u;for(const p of[71,75.5])n.add("mcyl",t,p,d,66,u*2,228,u*2,X.GUN,Pt(i),po),n.add("mcyl",t,66,d,p,u*2,228,u*2,X.GUN,Pt(i),_v);for(let p=86;p<290;p+=22)Xt(i,"box",t,68.6,77.9,a-3.6,a,p,p+1.6,X.DBG,Pt(i),!0),Xt(i,"box",t,p,p+1.6,a-3.6,a,68.6,77.9,X.DBG,Pt(i),!0);Xt(i,"bev",t,66,81,a-4.8,a,66,81,X.LBG,1,!0),Xt(i,"box",t,68.4,78.6,a-5.6,a-4.8,68.4,78.6,X.RED,1,!0);const f=new Re().setFromAxisAngle(new D(0,1,0),Math.PI/4).premultiply(ia);for(let p=86;p<296;p+=9)p>Ws-dr-6&&p<Ws+dr+6||n.add("strip",t,p,a,p,1.2,.4,6,X.E_ORANGE,.9,f);for(let p=84;p<288;p+=8)Xt(i,"strip",t,111.4,112.6,a-.4,a,p,p+5.5,X.E_ORANGE,.85,!0),Xt(i,"strip",t,p,p+5.5,a-.4,a,111.4,112.6,X.E_ORANGE,.85,!0);const h=11;for(let p=c+1;p<292;p+=h)for(let _=c+1;_<292;_+=h){const m=nr[Math.floor(s()*5)],g=nr[Math.floor(s()*5)],S=p+m/2+s()*(h-m),x=_+g/2+s()*(h-g),M=Math.max(m,g)/2+1;if(S+m/2>293||x+g/2>293||S-m/2<Pc+1||x-g/2<Pc+1||Wv(S,x,M)||Math.abs(S-73)<6+m/2||Math.abs(x-73)<6+g/2||Math.abs(S-112)<2+m/2||Math.abs(x-112)<2+g/2||Math.abs(S-x)<3+M)continue;const I=Math.min(S,x),P=I<110?.82:I<190?.58:.4;if(s()>P)continue;const U=s(),w=Ic(s);if(U<.12){const T=Math.min(m,g);n.add("cyl",t,S,a,x,T,1.6+Math.floor(s()*5)*.8,T,w===X.RED?X.DBG:w,Pt(i),ia)}else if(U<.2&&i.studs>300)Xt(i,"box",t,S-m/2,S+m/2,a-.8,a,x-g/2,x+g/2,e?X.LBG:X.DBG,Pt(i),!0),ca(i,t,S-m/2,S+m/2,x-g/2,x+g/2,a-.8,e?X.LBG:X.DBG,!0);else if(U<.27){Xt(i,"box",t,S-m/2,S+m/2,a-.8,a,x-g/2,x+g/2,X.BLACK,1,!0);for(let T=x-g/2+.4;T+.6<x+g/2;T+=1.2)Xt(i,"mbox",t,S-m/2+.3,S+m/2-.3,a-1.6,a-.8,T,T+.6,X.GUN,1,!0)}else if(U<.31){const T=Math.min(m,g);n.add("dome",t,S,a,x,T,T*.5,T,X.LBG,Pt(i),ia)}else{const T=.8*(1+Math.floor(s()*5));if(Xt(i,"bev",t,S-m/2+.1,S+m/2-.1,a-T,a,x-g/2+.1,x+g/2-.1,w,Pt(i),!0),s()<.35&&T<=3.2&&m>2.5&&g>2.5){const A=.8*(1+Math.floor(s()*3));Xt(i,"bev",t,S-m*.3,S+m*.3,a-T-A,a-T,x-g*.3,x+g*.3,Ic(s),Pt(i),!0)}else!r&&s()<.3&&i.studs>300&&ca(i,t,S-m/2,S+m/2,x-g/2,x+g/2,a-T,w,!0)}}}function Df(i,t,e,n,s){Xt(i,"box",t,e-s,e+s,-zn,-zn+2.4,n-s,n+s,X.DBG,Pt(i)),Xt(i,"box",t,e-s+1,e+s-1,-zn+2.4,-zn+3.2,n-s+1,n+s-1,X.LBG,Pt(i)),Xt(i,"box",t,e-s,e+s,zn-2.4,zn,n-s,n+s,X.DBG,Pt(i),!0),Xt(i,"box",t,e-s+1,e+s-1,zn-3.2,zn-2.4,n-s+1,n+s-1,X.LBG,Pt(i),!0)}function Kv(i,t,e,n){const s=i.fr[0][t],o=Lc*e,a=n,r=-zn+3.2,c=zn-3.2;Df(i,s,o,a,Hs),Xt(i,"box",s,o-10,o+10,r,c,a-10,a+10,X.BLACK,1);const l=e>0?3:1,u=e>0?1:3;for(let d=0;d<4;d++){if(d===l){gn(i,"boxC",s,o,a,10,d,-2.8,2.8,-20.8,20.8,0,.8,X.LBG,Pt(i)),gn(i,"strip",s,o,a,10,d,-1.2,1.2,-18.4,18.4,.8,1.6,X.E_ORANGE,1),gn(i,"boxC",s,o,a,10,d,-9.2,-3.6,-21.2,21.2,0,.6,X.DBG,Pt(i)),gn(i,"boxC",s,o,a,10,d,3.6,9.2,-21.2,21.2,0,.6,X.DBG,Pt(i));continue}const f=i.rng()<.35;if(gn(i,f?"mbox":"boxC",s,o,a,10,d,-9.2,-1.2,-21.2,21.2,0,.6,f?X.GUN:X.DBG,Pt(i)),gn(i,"boxC",s,o,a,10,d,1.2,9.2,-21.2,21.2,0,.6,X.DBG,Pt(i)),gn(i,"boxC",s,o,a,10,d,-10.4,10.4,15.2,16.8,0,1,X.RED,Pt(i)),gn(i,"boxC",s,o,a,10,d,-10.4,10.4,-16.8,-15.2,0,1,X.RED,Pt(i)),d===0||d===u)for(let h=0;h<4;h++)pr(i,"win",s,o,a,10,d,0,-11+h*6,.35,.8,1.6,X.E_ORANGE,.85)}}function Xv(i,t){const e=i.fr[0][t],n=Ws,s=Ws,o=-zn+3.2,a=zn-3.2;Df(i,e,n,s,dr),Xt(i,"box",e,n-30,n+30,o,a,s-30,s+30,X.BLACK,1);for(const r of[-1,1])for(const c of[-1,1]){const l=r>0?n+26.6:n-34,u=c>0?s+26.6:s-34;Xt(i,"box",e,l,l+7.4,o,a,u,u+7.4,X.LBG,Pt(i)),Xt(i,"boxC",e,l-.4,l+7.8,12,14.4,u-.4,u+7.8,X.RED,Pt(i))}for(let r=0;r<4;r++){gn(i,"boxC",e,n,s,30,r,-1.6,1.6,o,a,0,1.4,X.RED,Pt(i)),gn(i,"mbox",e,n,s,30,r,-25.6,-19.2,o+1,a-1,0,.8,X.GUN,Pt(i)),gn(i,"mbox",e,n,s,30,r,19.2,25.6,o+1,a-1,0,.8,X.GUN,Pt(i)),gn(i,"strip",e,n,s,30,r,-18.4,-3.2,-.6,.6,0,1,X.E_ORANGE,.9),gn(i,"strip",e,n,s,30,r,3.2,18.4,-.6,.6,0,1,X.E_ORANGE,.9);for(const c of[-17.6,-11.2,-5.6,3.2,8.8,15.2]){gn(i,"boxC",e,n,s,30,r,-17.6,-3.6,c-.8,c,0,.8,X.DBG,Pt(i)),gn(i,"boxC",e,n,s,30,r,3.6,17.6,c-.8,c,0,.8,X.DBG,Pt(i));for(const l of[-15.2,-11.2,-7.2,7.2,11.2,15.2])if(i.rng()<.85){const[u,d]=Fu(i.rng);pr(i,"win",e,n,s,30,r,l,c+.6,.35,1.6,1.6,u,d)}}}}function Oh(i,t){hu(i,"boxC",t,62,50,38,58,X.BLACK),hu(i,"boxC",t,50,38,50,58,X.DBG);const e=i.fr[t?1:0][0];i.kit.add("boxC",e,0,58,0,124,26,124,X.BLACK,1);const n=[{h:62,y0:26,y1:38},{h:50,y0:38,y1:50},{h:38,y0:50,y1:58}];for(const s of n)for(let o=0;o<4;o++){gn(i,"strip",e,0,0,-s.h,o,-s.h+3,s.h-3,s.y0+1,s.y0+2.2,0,.8,X.E_ORANGE,1.1);const a=Math.round(2*s.h/10);for(let r=0;r<=a;r++){const c=-s.h+3+(2*s.h-6)*r/a;gn(i,r%2?"mbox":"boxC",e,0,0,-s.h,o,c-1.2,c+1.2,s.y0+2.6,s.y1-.4,0,1.6,r%2?X.GUN:X.DBG,Pt(i))}}for(let s=0;s<4;s++){const o=i.fr[t?1:0][s];for(const[a,r]of ki(-50,62,14))Xt(i,"box",o,a+.2,r-.2,36.8,38,52,60,i.rng()<.5?X.BLACK:X.GUN,Pt(i),!0);for(const[a,r]of ki(-38,50,11))Xt(i,"box",o,a+.2,r-.2,48.8,50,40,48,X.DBG,Pt(i),!0)}}function ho(i,t,e,n,s,o,a,r,c,l,u,d,f=1){const h=i.K,p=new Nt().makeBasis(o,a,r);return p.scale(new D(c*h,l*h,u*h)),p.setPosition((e-a.x*l/2)*h,(n-a.y*l/2)*h,(s-a.z*l/2)*h),i.kit.addMatrix(t,p,d,f)}function qv(i){const t=mv,e=-70*Math.PI/180,n=70*Math.PI/180,s=10;for(let o=0;o<8;o++){const a=o*Math.PI/4+Math.PI/8,r=Math.cos(a),c=Math.sin(a);for(let f=0;f<s;f++){const h=e+(n-e)*f/s,p=e+(n-e)*(f+1)/s,_=(h+p)/2,m=new D(-Math.sin(_)*r,Math.cos(_),-Math.sin(_)*c),g=new D(Math.cos(_)*r,Math.sin(_),Math.cos(_)*c),S=new D().crossVectors(m,g),x=t*(p-h)+.5;ho(i,"mbox",t*g.x,t*g.y,t*g.z,S,m,g,2.4,x,2,f%2?X.DBG:X.GUN,Pt(i))}const l=new D(r,0,c),u=new D(0,1,0),d=new D().crossVectors(l,u);ho(i,"boxC",25.5*r,0,25.5*c,d,l,u,3.2,8.4,3.2,X.RED,1)}for(const o of[-38,0,38]){const a=o*Math.PI/180,r=t*Math.cos(a)+(o===0?.6:0),c=t*Math.sin(a),l=16;for(let u=0;u<l;u++){const d=(u+.5)/l*Math.PI*2,f=new D(-Math.sin(d),0,Math.cos(d)),h=new D(Math.cos(d),0,Math.sin(d)),p=new D().crossVectors(f,h),_=2*Math.PI*r/l+.3;ho(i,"mbox",r*h.x,c,r*h.z,p,f,h,1.6,_,1.6,X.GUN,Pt(i)),o===0&&u%2===0&&ho(i,"ebox",(r+1)*h.x,c,(r+1)*h.z,p,f,h,1,1.4,.6,X.E_GOLD,1)}}for(const o of[!1,!0]){const a=i.fr[o?1:0][0];i.kit.add("mcyl",a,0,26.6,0,22,3.6,22,X.GUN,1),i.kit.add("cyl",a,0,30.2,0,12,27.8,12,X.DBG,1),i.kit.add("cyl",a,0,38,0,15,1.6,15,X.RED,1),i.kit.add("cyl",a,0,48,0,15,1.6,15,X.RED,1)}}function $v(i,t,e){const n=i.K,s=ks[1].y1,o=new ne;Sf(o,22,6,28,1);const a=new ne;a.appendTransformed(o,new Nt().makeScale(n,n,n).setPosition(0,s*n,0),1);for(let h=0;h<a.colors.length;h+=3)a.colors[h]*=X.DBG.r,a.colors[h+1]*=X.DBG.g,a.colors[h+2]*=X.DBG.b;const r=new ve(a.toBufferGeometry(!0),t);r.name="Citadel_SiegeDish",e.push(r),i.kit.recordWorldBox(new cn(new D(-22*n,s*n,-22*n),new D(22*n,(s+6)*n,22*n)));const c=i.fr[0][0];i.kit.add("mcyl",c,0,s+1.2,0,4.8,5.2,4.8,X.GUN,1),i.kit.add("cyl",c,0,s+4.4,0,7,1.2,7,X.RED,1),i.kit.add("emit",c,0,s+5.6,0,3.2,3.2,3.2,X.E_ORANGE,1);const l=[],u=[[30,30],[0,30],[-30,30],[-30,0],[-30,-30],[0,-30],[30,-30],[30,0]],d=ks[0].y1,f=416;for(const[h,p]of u){const _=Math.atan2(p,h),m=h!==0&&p!==0?28:22,g=new D(m*Math.cos(_),f,m*Math.sin(_)),S=new D(h,d,p),x=g.clone().sub(S),M=x.length(),I=x.normalize(),P=new D(Math.cos(_),0,Math.sin(_)),U=P.clone().addScaledVector(I,-P.dot(I)).normalize(),w=new D().crossVectors(I,U),T=[5.6,4.8,4,3.2],A=[X.BLACK,X.RED,X.BLACK,X.DBG];for(let y=0;y<4;y++){const v=S.clone().addScaledVector(I,M*(y+.5)/4);ho(i,"boxC",v.x,v.y,v.z,w,I,U,T[y],M/4+.8,T[y],A[y],Pt(i))}const b=S.clone().addScaledVector(I,M*.45).addScaledVector(U,2.4);ho(i,"boxC",b.x,b.y,b.z,w,I,U,2,M*.4,1.6,X.LBG,1);const E=S.clone().addScaledVector(I,M+1.2);ho(i,"emit",E.x,E.y,E.z,w,I,U,3.2,3.2,3.2,X.E_ORANGE,1),l.push(E.clone().multiplyScalar(n)),Xt(i,"box",c,h-3.6,h+3.6,d,d+1.6,p-3.6,p+3.6,X.DBG,1)}return{dish:new D(0,400*n,0),rim:l,focal:new D(0,445*n,0)}}function Zv(i){const t=i.fr[1][0],e=ks[1].y1;i.kit.add("cyl",t,0,e,0,32,3.2,32,X.DBG,1),i.kit.add("cyl",t,0,e+3.2,0,24,4.8,24,X.BLACK,1),i.kit.add("mcyl",t,0,e+8,0,16,6,16,X.GUN,1),i.kit.add("cyl",t,0,e+14,0,8.8,5.2,8.8,X.RED,1),i.kit.add("mcyl",t,0,e+19.2,0,4,3.6,4,X.SILVER,1),i.kit.add("ebox",t,0,e+22.8,0,1.6,1.2,1.6,X.E_RED,1.4);for(let o=0;o<4;o++){const a=i.fr[1][o];Xt(i,"boxC",a,-.8,.8,e,e+12,6,18,X.DBG,1),Xt(i,"boxC",a,-1,1,e+12,e+13.6,6,12,X.RED,1),i.kit.add("ebox",a,0,e+9,18.2,1,1,.8,X.E_RED,1)}const n=ks[0].y1,s=[[30,30],[0,30],[-30,30],[-30,0],[-30,-30],[0,-30],[30,-30],[30,0]];for(const[o,a]of s)Xt(i,"box",t,o-2.4,o+2.4,n,n+2.4,a-2.4,a+2.4,X.DBG,1),i.kit.add("mcyl",t,o,n+2.4,a,1,14,1,X.SILVER,1),i.kit.add("ebox",t,o,n+16.4,a,1.2,1.2,1.2,X.E_RED,1.1)}function Qv(i,t){const e=i.kit;e.add("box",t,0,0,0,10,1.6,10,X.DBG,1),e.add("mcyl",t,0,1.6,0,8.4,1.2,8.4,X.GUN,1),e.add("box",t,0,2.8,-.8,7.2,3.2,8,X.BLACK,1),e.add("boxC",t,4.2,3.2,-.8,1.2,2.4,6,X.RED,1),e.add("boxC",t,-4.2,3.2,-.8,1.2,2.4,6,X.RED,1),e.add("slope",t,0,2.8,4.8,7.2,2.4,3.2,X.DBG,1,Uu),e.add("box",t,0,6,-1.2,6.4,.8,6.4,X.LBG,1);for(const n of[-2,2])for(const s of[-3.2,.8])e.add("stud",t,n,6.8,s,hr,Du,hr,X.LBG,1);for(const n of[-1.8,1.8])e.add("mcyl",t,n,4.4,2,1.2,10,1.2,X.GUN,1,po),e.add("mbox",t,n,3.5,12.4,1.8,1.8,1.6,X.GUN,1);e.add("win",t,0,5.3,3.3,4.8,.6,1,X.E_RED,1.2)}const jv=[{x:-190,lower:!0,name:"Shield Tower Alpha"},{x:-70,lower:!1,name:"Shield Tower Beta"},{x:70,lower:!1,name:"Shield Tower Gamma"},{x:190,lower:!0,name:"Shield Tower Delta"}],fu=60,Jv=12.2,tx=8;function ex(i,t,e){const n=Ei[0];Ce(i,"boxC",t,e-14,e+14,38,82,n-.4,n+4.4,X.DBG,1),Ce(i,"boxC",t,e-9,e+9,42,78,n+2.4,n+9,X.BLACK,1);for(const s of[-1,1])Ce(i,"boxC",t,e+(s>0?9:-11.4),e+(s>0?11.4:-9),40,80,n+2.4,n+11,X.LBG,1),Ce(i,"boxC",t,e+(s>0?9.6:-10.8),e+(s>0?10.8:-9.6),80,82.4,n+4,n+11,X.RED,1);Ce(i,"boxC",t,e-9.4,e+9.4,74,76.4,n+2.4,n+9.6,X.RED,1),Ce(i,"boxC",t,e-9.4,e+9.4,43.6,46,n+2.4,n+9.6,X.RED,1),i.kit.add("mcyl",t,e,fu,n+9,14,3.2,14,X.GUN,1,po);for(const s of[-1,1]){for(let o=0;o<3;o++)i.kit.add("win",t,e+5.6*s,49+o*3.2,n+9.35,1.6,1.6,1,X.E_ORANGE,1);for(let o=0;o<3;o++)i.kit.add("win",t,e+5.6*s,65+o*3.2,n+9.35,1.6,1.6,1,X.E_ORANGE,1)}}function zh(i,t){const e=Ei[0];Ce(i,"boxC",t,-17,17,76.8,79.2,e-.4,e+2.4,X.LBG,1),Ce(i,"boxC",t,-17,17,31.2,33.6,e-.4,e+2.4,X.LBG,1),Ce(i,"boxC",t,-17,-14.6,33.6,76.8,e-.4,e+2.4,X.LBG,1),Ce(i,"boxC",t,14.6,17,33.6,76.8,e-.4,e+2.4,X.LBG,1),Ce(i,"boxC",t,-17.4,17.4,79.2,80.8,e-.4,e+2.8,X.RED,1);for(let n=0;n<7;n++)i.kit.add("win",t,0,37+n*5.8,e+.4,24,.8,1,X.E_GOLD,.7+.05*n)}const Hh=36,kh=56,nu=2.5,Vh=3.8,Wh=`
varying vec3 vN;
varying vec3 vVd;
varying vec3 vObj;
void main() {
  vObj = position;
  vec4 mv = modelViewMatrix * vec4( position, 1.0 );
  vN = normalize( normalMatrix * normal );
  vVd = normalize( -mv.xyz );
  gl_Position = projectionMatrix * mv;
}
`,Uf=`
float cHash( vec3 p ) {
  p = fract( p * 0.3183099 + 0.1 );
  p *= 17.0;
  return fract( p.x * p.y * p.z * ( p.x + p.y + p.z ) );
}
float cNoise( vec3 x ) {
  vec3 i = floor( x );
  vec3 f = fract( x );
  f = f * f * ( 3.0 - 2.0 * f );
  return mix(
    mix( mix( cHash( i ), cHash( i + vec3( 1, 0, 0 ) ), f.x ), mix( cHash( i + vec3( 0, 1, 0 ) ), cHash( i + vec3( 1, 1, 0 ) ), f.x ), f.y ),
    mix( mix( cHash( i + vec3( 0, 0, 1 ) ), cHash( i + vec3( 1, 0, 1 ) ), f.x ), mix( cHash( i + vec3( 0, 1, 1 ) ), cHash( i + vec3( 1, 1, 1 ) ), f.x ), f.y ),
    f.z );
}
`,nx=`
uniform float uTime;
uniform float uHeat;
uniform float uR;
varying vec3 vN;
varying vec3 vVd;
varying vec3 vObj;
${Uf}
void main() {
  float f = clamp( dot( normalize( vN ), normalize( vVd ) ), 0.0, 1.0 );
  vec3 p = vObj / uR;
  float n = cNoise( p * 3.2 + vec3( 0.0, uTime * 0.7, 0.0 ) ) * 0.6 + cNoise( p * 7.5 - vec3( uTime * 1.1, 0.0, uTime * 0.4 ) ) * 0.4;
  // brick courses glowing through the plasma
  float lat = asin( clamp( p.y, -1.0, 1.0 ) );
  float lon = atan( p.z, p.x );
  float row = lat * 7.0;
  float col = lon * 9.0 / 3.14159 + mod( floor( row ), 2.0 ) * 0.5;
  vec2 cell = abs( fract( vec2( col, row ) ) - 0.5 );
  float seam = smoothstep( 0.43, 0.5, max( cell.x, cell.y ) );
  vec3 hot = vec3( 2.05, 0.74, 0.16 );
  vec3 rim = vec3( 2.0, 0.34, 0.04 );
  vec3 c = mix( rim, hot, smoothstep( 0.12, 1.0, f ) );
  c *= 0.7 + 0.55 * n;
  c *= 1.0 - 0.55 * seam;
  gl_FragColor = vec4( c * uHeat, 1.0 );
}
`,ix=`
varying vec3 vPosV;
varying vec3 vCenV;
void main() {
  vec4 mv = modelViewMatrix * vec4( position, 1.0 );
  vPosV = mv.xyz;
  vCenV = ( modelViewMatrix * vec4( 0.0, 0.0, 0.0, 1.0 ) ).xyz;
  gl_Position = projectionMatrix * mv;
}
`,sx=`
uniform float uGlow;
uniform float uR0;
uniform float uR1;
varying vec3 vPosV;
varying vec3 vCenV;
void main() {
  vec3 rd = normalize( vPosV );
  float t = dot( vCenV, rd );
  float d = length( vCenV - rd * t );
  float g = clamp( ( uR1 - d ) / ( uR1 - uR0 ), 0.0, 1.0 );
  g = g * g * ( 3.0 - 2.0 * g );
  g = pow( g, 2.2 );
  gl_FragColor = vec4( vec3( 1.0, 0.3, 0.05 ) * g * uGlow, 1.0 );
}
`,ox=`
uniform float uTime;
uniform float uAlpha;
varying vec3 vN;
varying vec3 vVd;
varying vec3 vObj;
${Uf}
void main() {
  float fr = 1.0 - abs( dot( normalize( vN ), normalize( vVd ) ) );
  float fres = pow( fr, 2.4 );
  vec3 p = normalize( vObj );
  float lat = asin( clamp( p.y, -1.0, 1.0 ) );
  float lon = atan( p.z, p.x );
  float row = ( lat / 3.14159 + 0.5 ) * 20.0;
  float col = ( lon / 6.28318 + 0.5 ) * 40.0 + mod( floor( row ), 2.0 ) * 0.5;
  vec2 cell = abs( fract( vec2( col, row ) ) - 0.5 );
  float line = smoothstep( 0.42, 0.5, max( cell.x, cell.y ) );
  float h = cHash( vec3( floor( col ), floor( row ), 3.0 ) );
  float sweep = exp( -pow( ( p.y - ( fract( uTime * 0.3 ) * 2.6 - 1.3 ) ) * 4.5, 2.0 ) );
  float spark = step( 0.965, fract( h * 17.0 + uTime * 0.45 ) );
  float shim = 0.75 + 0.25 * cNoise( p * 6.0 + vec3( uTime * 0.8 ) );
  float I = fres * 0.46 * shim + line * ( 0.035 + 0.3 * fres ) + sweep * 0.14 * ( 0.3 + line ) + spark * 0.26 + 0.006;
  gl_FragColor = vec4( vec3( 1.0, 0.16, 0.05 ) * I * uAlpha, 1.0 );
}
`;function Fx(i=420){const t=i/420,e=new Xe;e.name="ObsidianCitadel";const n=[],s={uTime:{value:0},uCK:{value:t},uCoreColor:{value:new zt(1,.33,.08)},uCoreI:{value:nu},uCoreR:{value:92*t}},o=new Pn({color:16777215,roughness:.5,metalness:0,vertexColors:!0,envMapIntensity:.5});Uh(o,s,"citadel-hull");const a=new Pn({color:16777215,roughness:.34,metalness:.7,vertexColors:!0,envMapIntensity:.8});Uh(a,s,"citadel-metal");const r=new Pn({color:2757126,emissive:16741412,emissiveIntensity:2.5,roughness:.35,vertexColors:!0});Ev(r,s,"citadel-ember");const c=new Pn({color:2755845,emissive:16735256,emissiveIntensity:3.4,roughness:.4,vertexColors:!0});Av(c,s,"citadel-strip");const l=new Pn({color:3804166,emissive:16730644,emissiveIntensity:3.2,roughness:.3,vertexColors:!0});n.push(o,a,r,c,l);const u=new Rv;u.define("boxC","Citadel_Bricks",zs(!0),o),u.define("box","Citadel_Plates",zs(!1),o),u.define("bev","Citadel_Greebles",zs(!1,.07),o),u.define("mbox","Citadel_MetalBricks",zs(!0),a),u.define("mboxO","Citadel_MetalPlates",zs(!1),a),u.define("stud","Citadel_Studs",xv(6),o),u.define("slope","Citadel_Slopes",Mv(),o),u.define("cyl","Citadel_RoundBricks",Dh(10),o),u.define("mcyl","Citadel_Conduits",Dh(10),a),u.define("dome","Citadel_Domes",Sv(),o),u.define("win","Citadel_EmberWindows",yv(),r),u.define("ebox","Citadel_EmberLamps",zs(!0),r),u.define("strip","Citadel_LightStrips",zs(!1),c),u.define("emit","Citadel_SiegeEmitters",zs(!0),l);const d={kit:u,rng:Os(6221122),K:t,fr:Cv(t),studs:3500},f=[];d.rng=Os(901),Gh(d,!0),d.rng=Os(902),Gh(d,!1),d.rng=Os(903);const h=[];for(let k=0;k<4;k++)for(const z of[-1,1])for(const q of Iu){Kv(d,k,z,q);const J=new D(Lc*z,0,q).applyMatrix4(d.fr[0][k]);h.push({x:_c(J.x),z:_c(J.z),halfWidth:Hs*t})}for(let k=0;k<4;k++){Xv(d,k);const z=new D(Ws,0,Ws).applyMatrix4(d.fr[0][k]);h.push({x:_c(z.x),z:_c(z.z),halfWidth:dr*t})}d.rng=Os(904),Oh(d,!1),Oh(d,!0),qv(d),d.rng=Os(1001),Fh(d,!1),d.rng=Os(2002),Fh(d,!0),d.rng=Os(3003);const p=$v(d,o,f);Zv(d);for(let k=0;k<4;k++)zh(d,d.fr[1][k]),zh(d,d.fr[0][k]);const _=[],m=[];let g=0;for(const k of[!1,!0]){const z=k?If:Pf;for(const q of z){const J=Ei[q],j=Ei[q+1],rt=na[q+1],ft=(J+j)/2-3;for(let vt=0;vt<4;vt++){const dt=new D(ft,rt,ft).applyMatrix4(d.fr[k?1:0][vt]),lt=Math.atan2(dt.x,dt.z),gt=new Nt().makeTranslation(dt.x,dt.y,dt.z);gt.multiply(new Nt().makeRotationY(lt)),k&&gt.multiply(new Nt().makeRotationZ(Math.PI)),gt.multiply(new Nt().makeScale(t,t,t)),u.capture=[],Qv(d,gt);const V=u.capture;u.capture=null;const Ct=new D(0,k?-1:1,0),_t=new D(Math.sin(lt),0,Math.cos(lt)),Mt=dt.clone().addScaledVector(Ct,6*t),xt=new Xe;xt.name=`CitadelTurret_${g}`,e.add(xt),_.push({group:xt,refs:V,shown:!0}),m.push({id:`citadel_turret_${g}`,name:`Ledge Heavy Cannon #${g+1}`,kind:"turret",faction:"dark",parentId:"citadel",mesh:xt,localPosition:Mt,worldPosition:Mt.clone(),radius:18*t,hp:300,maxHp:300,destroyed:!1,brickColors:[Le("DARK_BLUISH_GRAY"),Le("BLACK"),Le("DARK_RED"),Le("GUNMETAL")],muzzleOffset:Ct.clone().multiplyScalar(4.4*t).addScaledVector(_t,14*t)}),g++}}}const S=[],x=[];for(let k=0;k<4;k++)for(const z of[-1,1])Xt(d,"strip",d.fr[0][k],17*z-.6,17*z+.6,34,80,Ei[0],Ei[0]+1.2,X.E_ORANGE,1);jv.forEach((k,z)=>{const q=d.fr[k.lower?1:0][0],J=k.lower?-k.x:k.x;u.capture=[],ex(d,q,J);const j=u.capture;u.capture=null;const rt=new Xe;rt.name=`CitadelDefenseNode_${z}`,e.add(rt),_.push({group:rt,refs:j,shown:!0});const ft=new Pn({color:5901832,emissive:16727068,emissiveIntensity:2.6,roughness:.25,metalness:.05});x.push(ft),n.push(ft);const vt=new ne;bu(vt,5.6,5,16,6,1,!1);const dt=new Nt().copy(q).multiply(new Nt().makeTranslation(J,fu,Ei[0]+Jv)).multiply(new Nt().makeRotationFromQuaternion(po)),lt=new ne;lt.appendTransformed(vt,dt,1);const gt=new ve(lt.toBufferGeometry(!1),ft);gt.name=`CitadelDefenseBeacon_${z}`,rt.add(gt),u.recordWorldBox(new cn().setFromBufferAttribute(gt.geometry.getAttribute("position")));const V=new D(J,fu,Ei[0]+tx).applyMatrix4(q);S.push({id:`citadel_defense_node_${z}`,name:k.name,kind:"defense_node",faction:"dark",parentId:"citadel",mesh:rt,localPosition:V,worldPosition:V.clone(),radius:26*t,hp:520,maxHp:520,destroyed:!1,brickColors:[Le("DARK_BLUISH_GRAY"),Le("BLACK"),Le("LIGHT_BLUISH_GRAY"),Le("DARK_RED")],beaconMaterial:ft})});const M={uTime:s.uTime,uHeat:{value:1},uR:{value:Gi*t}},I=new Fe({uniforms:M,vertexShader:Wh,fragmentShader:nx}),P=new ve(new jr(Gi*t,48,32),I);P.name="Citadel_ReactorCore",u.recordWorldBox(new cn(new D(-Gi*t,-Gi*t,-Gi*t),new D(Gi*t,Gi*t,Gi*t)));const U={uGlow:{value:1.1},uR0:{value:Gi*t*.9},uR1:{value:Hh*t}},w=new Fe({uniforms:U,vertexShader:ix,fragmentShader:sx,transparent:!0,depthWrite:!1,blending:2,side:1}),T=new ve(new jr(kh*t,32,20),w);T.name="Citadel_CoreHalo",T.userData.noAO=!0;const A={uTime:s.uTime,uAlpha:{value:1}},b=new Fe({uniforms:A,vertexShader:Wh,fragmentShader:ox,transparent:!0,depthWrite:!1,blending:2,side:2}),E=new ve(new jr(pv*t,48,32),b);E.name="Citadel_CoreShield",E.userData.noAO=!0,E.renderOrder=2,T.renderOrder=1,n.push(I,w,b);const y=new Xe;y.name="Citadel_ReactorAssembly",y.add(P,T,E),e.add(y);const v=new ip(16742960,900*t*t,360*t,2);v.name="Citadel_CoreLight",e.add(v);for(const k of u.batches.values()){if(k.count===0){k.geo.dispose();continue}const z=new P0(k.geo,k.mat,k.count);z.name=k.name,z.instanceMatrix.array.set(k.m),z.instanceMatrix.needsUpdate=!0;const q=new iu(new Float32Array(k.c),3);z.instanceColor=q,z.computeBoundingSphere(),z.computeBoundingBox(),z.castShadow=!1,z.receiveShadow=!1,k.mesh=z,e.add(z)}for(const k of f)e.add(k);const C=new Float32Array(16),G=_.map(k=>({p:k,refs:k.refs.map(([z,q])=>{const J=u.batches.get(z);return{mesh:J.mesh,index:q,m:new Float32Array(J.m.slice(q*16,q*16+16))}}).filter(z=>z.mesh)})),N=bv(u.parts,.3*t,24*t);if(N.components>1){const k=N.detached.slice(0,6).map(z=>{const q=z*6;return`(${((u.parts[q]+u.parts[q+3])/2).toFixed(1)}, ${((u.parts[q+1]+u.parts[q+4])/2).toFixed(1)}, ${((u.parts[q+2]+u.parts[q+5])/2).toFixed(1)})`});console.warn(`[Citadel] ${N.detached.length} detached parts in ${N.components-1} loose groups, e.g. ${k.join(" ")}`)}const R=Ei.map((k,z)=>({yMin:na[z]*t,yMax:na[z+1]*t,halfWidth:k*t}));for(const k of ks)R.push({yMin:k.y0*t,yMax:k.y1*t,halfWidth:k.hw*t});const L={baseHalfWidth:Ei[0]*t,apexHeight:Ph*t,seamHalfHeight:zn*t,steps:R,pylons:h,laneHalfWidth:uo*t,coreRadius:Gi*t},F={id:"citadel_reactor_core",name:"Reactor Core",kind:"reactor_core",faction:"dark",parentId:"citadel",mesh:y,localPosition:new D(0,0,0),worldPosition:new D(0,0,0),radius:Gi*t,hp:950,maxHp:950,destroyed:!1,invulnerable:!0,brickColors:[Le("GUNMETAL"),Le("DARK_BLUISH_GRAY"),Le("ORANGE"),Le("BRIGHT_LIGHT_ORANGE")]};let Y=!1;const H={id:"citadel",name:"Obsidian Citadel",root:e,radius:Ph*t,shape:L,hp:3e3,maxHp:3e3,destroyed:!1,coreExposed:!1,siegeBeamDishLocalPos:p.dish,siegeBeamRimLocalPoints:p.rim,siegeBeamFocalLocalPos:p.focal,defenseNodes:S,reactorCore:F,turretSubsystems:m,brickColors:[Le("BLACK"),Le("DARK_BLUISH_GRAY"),Le("GUNMETAL"),Le("DARK_RED"),Le("LIGHT_BLUISH_GRAY")],setCoreExposed:k=>{Y=k,H.coreExposed=k,F.invulnerable=!k,E.visible=!k,U.uR1.value=(k?kh:Hh)*t,s.uCoreI.value=k?Vh:nu,v.intensity=(k?1600:900)*t*t},updateAnimation:(k,z)=>{s.uTime.value=z;const q=1+.06*Math.sin(z*2.2)+.03*Math.sin(z*5.3+1.1);if(F.destroyed)M.uHeat.value=.25,U.uGlow.value=.15,s.uCoreI.value=.6,v.intensity=400*t*t;else if(Y){const J=1+.12*Math.sin(z*7)+.06*Math.sin(z*13);M.uHeat.value=1.45*J,U.uGlow.value=1.6*J,s.uCoreI.value=Vh*J}else M.uHeat.value=q,U.uGlow.value=1.1*q,s.uCoreI.value=nu*q,A.uAlpha.value=.9+.1*Math.sin(z*3.1);l.emissiveIntensity=3+Math.sin(z*2.5)*.6;for(let J=0;J<S.length;J++)S[J].destroyed||(x[J].emissiveIntensity=2.4+Math.sin(z*4+J*1.7)*.7);for(const J of G){const j=J.p.group.visible;if(j!==J.p.shown){J.p.shown=j;for(const rt of J.refs)rt.mesh.instanceMatrix.array.set(j?rt.m:C,rt.index*16),rt.mesh.instanceMatrix.needsUpdate=!0}}},dispose:()=>{e.traverse(k=>{const z=k;z.isMesh&&z.geometry.dispose()});for(const k of n)k.dispose()}};return H}function _c(i){return Math.round(i*1e3)/1e3}export{en as $,lx as A,bi as B,zt as C,cx as D,Lx as E,Fc as F,Xe as G,mx as H,cf as I,Tx as J,Vs as K,px as L,Pn as M,gx as N,ke as O,Uc as P,Re as Q,Px as R,Fe as S,bd as T,ns as U,D as V,li as W,vx as X,gu as Y,Cx as Z,ci as _,ve as a,Bx as a0,Nx as a1,Fx as a2,w0 as a3,xx as a4,K_ as a5,pe as a6,af as a7,uf as a8,rf as a9,U0 as aa,Mx as ab,bx as ac,cn as ad,fl as ae,la as af,rx as ag,lf as ah,Ex as ai,N0 as aj,ip as b,wx as c,iu as d,_x as e,P0 as f,Nt as g,Rx as h,yx as i,mo as j,ta as k,fx as l,Ai as m,_s as n,hx as o,dx as p,ux as q,sa as r,bt as s,Ix as t,i2 as u,ax as v,dn as w,Sx as x,jr as y,Ax as z};

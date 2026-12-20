// GLSL for what hangs in the air and what is left on the surfaces (fx.js).
import { LENS_PARS } from './lens-shaders.js';

/** The key light as the air sees it: a spot or a distant light. */
export const KEY_PARS = /* glsl */ `
uniform vec3 uKeyPos;
uniform vec3 uKeyDir; // the way the light travels
uniform vec4 uKeyCone; // cosine where the beam ends, where it is full, 1 for a distant light, 1 when there is a shadow map
uniform vec3 uKeyColor;
vec3 keyLight( vec3 p ) {
	vec3 d = p - uKeyPos;
	float r2 = max( dot( d, d ), 0.0016 );
	return uKeyColor * ( uKeyCone.z > 0.5 ? 1.0 : smoothstep( uKeyCone.x, uKeyCone.y, dot( d, uKeyDir ) / sqrt( r2 ) ) / r2 );
}`;
/** Its shadow map. Fragment stage only: Direct3D cannot compare shadow maps while placing vertices. */
export const SHADOW_PARS = /* glsl */ `
uniform highp sampler2DShadow tKey;
uniform mat4 uKeyMatrix;
float keyShadow( vec3 p ) {
	vec4 s = uKeyMatrix * vec4( p, 1.0 );
	vec3 q = s.xyz / max( s.w, 1e-5 );
	float seen = textureLod( tKey, vec3( q.xy, q.z - 0.0006 ), 0.0 );
	bool inside = uKeyCone.w > 0.5 && s.w > 0.0 && q.z < 1.0 && all( lessThan( abs( q.xy - 0.5 ), vec2( 0.5 ) ) );
	return inside ? seen : 1.0;
}`;

// The beam: light scattered toward the lens by fine haze, added up along each line of sight.
// Samples are spaced by the angle they make at the lamp, so a handful is enough close to it.
export const BEAM_VERT = /* glsl */ `
out vec3 vRay;
out vec2 vUv;
uniform mat4 uUnproject;
void main() {
	vUv = uv;
	vec4 p = uUnproject * vec4( position.xy, 1.0, 1.0 );
	vRay = p.xyz / p.w - cameraPosition;
	gl_Position = vec4( position.xy, 0.0, 1.0 );
}`;
export const BEAM_FRAG = /* glsl */ `
in vec3 vRay;
in vec2 vUv;
out vec4 oCol;
uniform sampler2D tNoise;
uniform float uTime;
uniform float uHaze;
uniform vec4 uBeam; // how tightly the light gathers round the middle of the beam, forward scatter, height above the desk where the haze thins out, how narrow that middle is
uniform vec3 uBeamDir; // the way the lamp head points
uniform float uReach; // how far from the camera haze is drawn, metres
uniform int uSteps;
uniform vec3 uForward;
${LENS_PARS}
${KEY_PARS}
${SHADOW_PARS}
void main() {
	vec3 dir = normalize( vRay );
	float far = min( halfDist( ivec2( gl_FragCoord.xy ) ) / max( dot( dir, uForward ), 0.05 ), uReach );
	// where the samples start is different at every point and every moment, so what is left of the steps looks like film grain
	vec2 n0 = texture( tNoise, gl_FragCoord.xy / 256.0 + fract( uTime * vec2( 7.13, 11.7 ) ) ).rg;
	// the four points of every square share the gap between two steps evenly, trading places every frame, and the last pass averages them
	ivec2 sq = ivec2( gl_FragCoord.xy ) & 1;
	float jitter = ( float( ( ( sq.x ^ sq.y ) * 2 + sq.y + int( uTime * 60.0 ) ) & 3 ) + fract( n0.r * 13.0 + n0.g * 7.0 ) ) * 0.25;
	vec3 to = uKeyPos - cameraPosition;
	float mid = dot( to, dir );
	float h = sqrt( max( dot( to, to ) - mid * mid, 1e-5 ) );
	float a0 = atan( - mid / h ), a1 = atan( ( far - mid ) / h );
	float stepA = ( a1 - a0 ) / float( uSteps );
	vec3 sum = vec3( 0.0 );
	for ( int i = 0; i < uSteps; i ++ ) {
		float t = mid + h * tan( a0 + ( float( i ) + jitter ) * stepA );
		vec3 p = cameraPosition + dir * t;
		vec3 d = p - uKeyPos;
		float r = length( d ), c = dot( d, uKeyDir ) / r;
		float beam = smoothstep( uKeyCone.x, uKeyCone.y, c ) * mix( 1.0, pow( max( dot( d, uBeamDir ) / r, 0.0 ), uBeam.w ), uBeam.x );
		// slow, uneven haze
		float cloud = 0.75 + 0.5 * texture( tNoise, p.xz * 0.011 + vec2( uTime * 0.00009, p.y * 0.013 ) ).g;
		// light scattered on toward the lens is stronger than light scattered back
		float phase = mix( 1.0, 1.6 / ( 1.0 + 4.0 * ( 1.0 + dot( d / r, dir ) ) ), uBeam.y );
		// thins out well before the blurred things behind, whose sharp outlines would otherwise be cut into it
		sum += beam * cloud * phase * keyShadow( p ) * smoothstep( uReach, uReach * 0.4, t ) * smoothstep( uBeam.z * 1.6, uBeam.z, p.y );
	}
	// the spacing already carries the fall-off with distance
	oCol = vec4( uKeyColor * sum * stepA / h * uHaze, 0.0 );
}`;

// Dust hanging in the air: each mote a small disc that swells as it leaves the focus.
export const DUST_VERT = /* glsl */ `
in vec4 aSeed;
uniform vec3 uBox; // the block of air that follows the camera
uniform vec3 uMid;
uniform vec4 uDust; // mote size, brightness, forward scatter, how fast it drifts
uniform vec2 uAirSize;
uniform float uTime;
uniform vec4 uGust[ 4 ]; // a landing: x, y, z, how long ago
uniform float uGustPower[ 4 ];
out vec2 vP;
out vec3 vCol;
out vec2 vZ;
out float vSoft;
flat out vec3 vAt;
${LENS_PARS}
${KEY_PARS}
void main() {
	vec3 s = aSeed.xyz;
	float t = uTime * uDust.w;
	vec3 p = s * uBox + vec3( t * ( 0.35 + s.y ), t * ( s.z - 0.62 ) * 0.5, t * ( s.x - 0.5 ) * 0.8 );
	p += 0.012 * vec3( sin( uTime * ( 0.21 + s.z * 0.3 ) + s.x * 40.0 ), sin( uTime * ( 0.17 + s.x * 0.3 ) + s.y * 40.0 ), cos( uTime * ( 0.19 + s.y * 0.3 ) + s.z * 40.0 ) );
	vec3 rel = mod( p - uMid + 0.5 * uBox, uBox ) - 0.5 * uBox;
	p = uMid + rel;
	vec3 e = abs( rel ) / ( 0.5 * uBox );
	float fade = smoothstep( 1.0, 0.82, e.x ) * smoothstep( 1.0, 0.82, e.y ) * smoothstep( 1.0, 0.82, e.z );
	for ( int i = 0; i < 4; i ++ ) {
		// the air a landing pushes out carries the dust with it, then lets it settle back
		vec3 g = p - uGust[ i ].xyz;
		float age = uGust[ i ].w, d2 = dot( g, g );
		float k = uGustPower[ i ] * exp( - d2 * 160.0 ) * ( 1.0 - exp( - age * 7.0 ) ) * exp( - age * 0.8 );
		p += ( g / sqrt( d2 + 1e-4 ) + vec3( 0.0, 0.8, 0.0 ) ) * k;
	}
	vec4 v = viewMatrix * vec4( p, 1.0 );
	float z = - v.z;
	float blur = abs( blurAt( z ) ) * uAirSize.y;
	float perM = projectionMatrix[ 1 ][ 1 ] * 0.5 * uAirSize.y / max( z, 0.01 );
	float r0 = uDust.x * ( 0.5 + aSeed.w ) * perM;
	float R = max( r0, 0.55 ) + min( blur, 22.0 );
	float spread = max( r0, 0.55 ); // light is shared out over the disc, though not quite all of it, so big discs still show
	fade *= pow( spread / R, 1.35 ) * min( 1.0, r0 * r0 / ( spread * spread ) + 0.15 );
	fade *= smoothstep( 0.035, 0.09, z );
	vec3 toEye = normalize( cameraPosition - p );
	vec3 ray = uKeyCone.z > 0.5 ? uKeyDir : normalize( p - uKeyPos );
	float phase = mix( 1.0, 2.2 / ( 1.0 + 5.0 * ( 1.0 - dot( ray, toEye ) ) ), uDust.z );
	// each mote turns slowly and catches the light now and then
	float wink = 0.55 + 0.9 * pow( 0.5 + 0.5 * sin( uTime * ( 0.6 + aSeed.w * 1.7 ) + s.x * 90.0 ), 4.0 );
	vAt = p;
	vCol = keyLight( p ) * uDust.y * fade * phase * wink;
	vP = position.xy * 2.0;
	vZ = vec2( z, 0.006 );
	vSoft = 1.0 / max( R, 1.0 );
	gl_Position = projectionMatrix * v;
	gl_Position.xy += position.xy * 2.0 * ( R + 1.0 ) * 2.0 / uAirSize * gl_Position.w;
	vP *= ( R + 1.0 ) / R;
	if ( max( vCol.r, vCol.g ) < 0.0006 ) gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 ); // nothing to see: do not draw it
}`;
export const DUST_FRAG = /* glsl */ `
in vec2 vP;
in vec3 vCol;
in vec2 vZ;
in float vSoft;
flat in vec3 vAt;
out vec4 oCol;
uniform vec2 uAirSize;
${LENS_PARS}
${KEY_PARS}
${SHADOW_PARS}
void main() {
	float r = length( vP );
	float a = smoothstep( 1.0 + vSoft, 1.0 - vSoft * 1.5, r ) * ( 0.8 + 0.5 * smoothstep( 0.55, 0.95, r ) );
	// hidden by whatever stands in front of it, and never drawn across the hand and board, where it would read as dirt on the picture
	float z = halfDist( ivec2( gl_FragCoord.xy ) );
	a *= smoothstep( 1.25, 1.6, z / uLens.x );
	a *= smoothstep( 0.0, vZ.y, z - vZ.x ) * keyShadow( vAt );
	oCol = vec4( vCol * a, 0.0 );
}`;

// The small lights out of focus: one clean disc each, with the bright rim and the lemon shape of a real lens.
export const BULB_VERT = /* glsl */ `
in vec4 aBulb; // where, how bright
in vec3 aTint;
uniform vec4 uBulb; // light, size of a bulb, brighter rim, squeeze toward the corners
uniform vec2 uAirSize;
out vec2 vP;
out vec4 vCol;
flat out vec3 vDisc; // distance, softness of the edge, squeeze
flat out vec2 vOut;
${LENS_PARS}
void main() {
	vec4 v = viewMatrix * vec4( aBulb.xyz, 1.0 );
	float z = - v.z;
	float blur = abs( blurAt( max( z, 0.01 ) ) ) * uAirSize.y;
	float r0 = max( uBulb.y * projectionMatrix[ 1 ][ 1 ] * 0.5 * uAirSize.y / max( z, 0.01 ), 0.4 );
	float R = blur + r0;
	vec4 at = projectionMatrix * v;
	vec2 ndc = at.xy / at.w;
	// how much of the lens sees the bulb past whatever stands in the way
	float seen = 0.0;
	for ( int i = 0; i < 5; i ++ ) {
		vec2 o = i == 0 ? vec2( 0.0 ) : vec2( i & 1, ( i - 1 ) >> 1 ) * 2.0 - 1.0;
		vec2 uv = ndc * 0.5 + 0.5 + o * r0 * 0.6 / uAirSize;
		bool off = any( greaterThan( abs( uv - 0.5 ), vec2( 0.5 ) ) );
		seen += off || viewDist( textureLod( tDepth, uv, 0.0 ).x ) > z - 0.03 ? 0.2 : 0.0;
	}
	vCol = vec4( aTint * aBulb.w * uBulb.x * seen * r0 * r0 / ( R * R ) * smoothstep( 1.0, 4.0, blur ), 0.0 );
	vDisc = vec3( z, 1.3 / max( R, 1.3 ), uBulb.w );
	vOut = ndc * vec2( uAirSize.x / uAirSize.y, 1.0 ) * 0.5;
	vP = position.xy * 2.0 * ( R + 1.5 ) / R;
	gl_Position = z > 0.02 && seen > 0.0 ? at + vec4( position.xy * 2.0 * ( R + 1.5 ) * 2.0 / uAirSize * at.w, 0.0, 0.0 ) : vec4( 2.0, 2.0, 2.0, 1.0 );
}`;
export const BULB_FRAG = /* glsl */ `
in vec2 vP;
in vec4 vCol;
flat in vec3 vDisc;
flat in vec2 vOut;
out vec4 oCol;
uniform vec4 uBulb;
uniform vec2 uAirSize;
${LENS_PARS}
void main() {
	float r = length( vP ), cut = length( vP + vOut * vDisc.z );
	float a = smoothstep( 1.0 + vDisc.y, 1.0 - vDisc.y, r ) * smoothstep( 1.1 + vDisc.y, 1.1 - vDisc.y, cut );
	a *= 1.0 + uBulb.z * smoothstep( 0.6, 0.97, r );
	float z = halfDist( ivec2( gl_FragCoord.xy ) );
	// hidden by anything sharper in front of it (the hand, the board); something as blurred as the disc itself lets it through
	float own = max( abs( blurAt( vDisc.x ) ), 1e-5 );
	a *= max( smoothstep( 0.85, 0.95, z / vDisc.x ), smoothstep( 0.5, 0.85, blurAt( z ) / own ) );
	oCol = vCol * a;
}`;

// Puffs of dust and falling grains, thrown by the board. Everything after the throw is worked out here from its age.
export const PUFF_VERT = /* glsl */ `
in vec4 aFrom; // where, and when
in vec4 aMove; // speed, and how long it lasts
in vec4 aLook; // size at the start, at the end, how thick, how much it falls (0 drifts, 1 drops like sand)
in vec4 aMore; // height of the surface, how light its colour is, a number of its own, unused
uniform float uTime;
uniform vec2 uAirSize;
uniform vec3 uPuffColor;
uniform vec3 uPuffFill;
out vec2 vP;
out vec4 vCol;
out vec3 vZ;
flat out vec3 vAt;
flat out vec3 vLit;
${LENS_PARS}
${KEY_PARS}
void main() {
	float age = uTime - aFrom.w, life = aMove.w, k = age / life;
	if ( age < 0.0 || k >= 1.0 ) { gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 ); return; }
	float drag = mix( 5.5, 1.5, aLook.w );
	vec3 p = aFrom.xyz + aMove.xyz * ( 1.0 - exp( - drag * age ) ) / drag;
	p.y -= aLook.w * 2.6 * age * age;
	p.y = max( p.y, aMore.x + 0.0003 );
	float size = mix( aLook.x, aLook.y, 1.0 - exp( - 3.5 * k ) );
	vec4 v = viewMatrix * vec4( p, 1.0 );
	float z = - v.z;
	float perM = projectionMatrix[ 1 ][ 1 ] * 0.5 * uAirSize.y / max( z, 0.01 );
	float R = size * perM + abs( blurAt( z ) ) * uAirSize.y * 0.7;
	float thin = min( 1.0, size * size * perM * perM / ( R * R ) );
	float grain = step( 0.5, aLook.w );
	float a = aLook.z * smoothstep( 0.0, mix( 0.07, 0.02, grain ), k ) * pow( 1.0 - k, mix( 1.6, 0.6, grain ) ) * thin;
	vAt = p;
	vLit = uPuffColor * aMore.y * keyLight( p ) * 0.3183 * a;
	vCol = vec4( uPuffColor * aMore.y * uPuffFill * a, a );
	vP = position.xy * 2.0;
	vZ = vec3( z, mix( size * 1.2, 0.0012, grain ), aMore.z + grain * 8.0 );
	gl_Position = projectionMatrix * v;
	vec2 stretch = mix( vec2( 1.35, 0.72 ), vec2( 1.0 ), grain );
	gl_Position.xy += position.xy * stretch * 2.0 * max( R, 0.8 ) * 2.0 / uAirSize * gl_Position.w;
}`;
export const PUFF_FRAG = /* glsl */ `
in vec2 vP;
in vec4 vCol;
in vec3 vZ;
flat in vec3 vAt;
flat in vec3 vLit;
out vec4 oCol;
uniform vec2 uAirSize;
uniform sampler2D tNoise;
${LENS_PARS}
${KEY_PARS}
${SHADOW_PARS}
void main() {
	float r = length( vP );
	float a = smoothstep( 1.0, 0.25, r );
	if ( vZ.z < 4.0 ) {
		// ragged, not a ball: a slow swirl of soft noise eats into the edge
		vec2 q = vP * 0.011 + vZ.z * 7.3;
		float n = texture( tNoise, q ).r * 0.5 + texture( tNoise, q * 2.1 + 0.37 ).g * 0.3 + texture( tNoise, q * 4.3 + 0.71 ).b * 0.2;
		a *= a * smoothstep( 0.22, 0.95, n + 0.25 * ( 1.0 - r ) );
	}
	float z = halfDist( ivec2( gl_FragCoord.xy ) );
	a *= smoothstep( - 0.0004, vZ.y, z - vZ.x );
	oCol = ( vCol + vec4( vLit * keyShadow( vAt ), 0.0 ) ) * a;
}`;

// Marks left on the surfaces. They scale the light already there, so they sit right in lamp light and in shade.
export const MARK_VERT = /* glsl */ `
in vec4 aAt; // middle, half length
in vec4 aWay; // heading, slope along it, half width, strength
in vec4 aKind; // tint, and a number of its own
out vec2 vP;
out vec2 vLen;
out vec4 vKind;
void main() {
	float s = sin( aWay.x ), c = cos( aWay.x ), sp = sin( aWay.y ), cp = cos( aWay.y );
	vec3 along = vec3( - s * cp, sp, - c * cp ), side = vec3( c, 0.0, - s );
	vP = position.xy * 2.0;
	vLen = vec2( aAt.w, aWay.z );
	vKind = vec4( aKind.rgb * aWay.w, aKind.w );
	vec3 p = aAt.xyz + along * vP.y * aAt.w + side * vP.x * aWay.z;
	vec4 v = viewMatrix * vec4( p, 1.0 );
	v.xyz *= 1.0 - 0.0011 / max( - v.z, 0.02 ); // a millimetre toward the lens, so it never fights with the surface under it
	gl_Position = aWay.w > 0.0 ? projectionMatrix * v : vec4( 2.0, 2.0, 2.0, 1.0 );
}`;
export const MARK_FRAG = /* glsl */ `
in vec2 vP;
in vec2 vLen;
in vec4 vKind;
out vec4 oCol;
uniform sampler2D tNoise;
void main() {
	// broken up along the way it was dragged
	vec2 m = vP.yx * vLen; // metres: along, across
	float n = texture( tNoise, vec2( m.x * 0.55 + vKind.w, m.y * 6.0 + vKind.w * 3.1 ) ).r;
	float fine = texture( tNoise, vec2( m.x * 2.2 - vKind.w, m.y * 11.0 ) ).g;
	float a = smoothstep( 1.0, 0.3, abs( vP.x ) ) * smoothstep( 1.0, 0.55, abs( vP.y ) );
	a *= smoothstep( 0.3, 0.62, n * 0.65 + fine * 0.35 );
	oCol = vec4( 1.0 + vKind.rgb * a, 1.0 );
}`;

// The board's own soft shadow where it meets the surface.
export const CONTACT_VERT = /* glsl */ `
in float aKeep;
out vec2 vQ;
out float vKeep;
void main() {
	vQ = uv; vKeep = aKeep;
	vec4 v = viewMatrix * vec4( position, 1.0 );
	v.xyz *= 1.0 - 0.0011 / max( - v.z, 0.02 );
	gl_Position = projectionMatrix * v;
}`;
export const CONTACT_FRAG = /* glsl */ `
in vec2 vQ; // metres in the board's own directions: across, along
in float vKeep;
out vec4 oCol;
uniform vec4 uContact; // height of the board over the surface, strength, half width, half length
uniform vec3 uWheel; // across, along, radius
float box( vec2 p, vec2 b, float r ) { vec2 d = abs( p ) - b + r; return length( max( d, 0.0 ) ) + min( max( d.x, d.y ), 0.0 ) - r; }
void main() {
	float h = uContact.x;
	float soft = 0.009 + h * 0.9;
	// light kept out by the deck, a centimetre up: wide and faint
	float deck = smoothstep( soft, - soft, box( vQ, uContact.zw, 0.012 ) ) * 0.62 / ( 1.0 + h * 45.0 );
	// and by the wheels, touching: small and dark
	vec2 w = abs( vQ ) - uWheel.xy;
	float d = length( w * vec2( 1.0, 0.75 ) );
	float wheel = smoothstep( 0.0052 + h * 0.8, 0.0008, d ) * 0.75 / ( 1.0 + h * h * 60000.0 );
	float k = 1.0 - ( 1.0 - deck ) * ( 1.0 - wheel );
	oCol = vec4( vec3( 1.0 - k * uContact.y * vKeep ) + vec3( 0.03, 0.012, 0.0 ) * k * vKeep, 1.0 );
}`;

// A spot of light on bare metal as the truck slides along a rail.
export const GLINT_FRAG = /* glsl */ `
in vec2 vUv;
out vec4 oCol;
uniform vec3 uColor;
void main() {
	vec2 p = vUv * 2.0 - 1.0;
	float r = length( p );
	float a = pow( max( 1.0 - r, 0.0 ), 3.0 ) + 0.35 * pow( max( 1.0 - abs( p.x ), 0.0 ), 6.0 ) * smoothstep( 0.09, 0.0, abs( p.y ) );
	oCol = vec4( uColor * a, 0.0 );
}`;

// GLSL for the lens (post.js) and for anything drawn in the air in front of it (fx.js).

export const FULL_VERT = /* glsl */ `
out vec2 vUv;
void main() { vUv = uv; gl_Position = vec4( position.xy, 0.0, 1.0 ); }`;

/** Depth and blur size. Distances in metres along the view; blur radius as a fraction of the picture height, negative in front of the focus. */
export const LENS_PARS = /* glsl */ `
uniform highp sampler2D tDepth;
uniform vec4 uLens; // focus distance, aperture, half-width of the sharp zone, strength in front of the focus
uniform vec2 uMaxBlur; // largest blur behind and in front of the focus
uniform vec2 uClip; // camera near and far
float viewDist( float d ) { return uClip.x * uClip.y / ( uClip.y - d * ( uClip.y - uClip.x ) ); }
float blurAt( float z ) {
	float d = 1.0 - uLens.x / max( z, 1e-4 );
	return d > 0.0 ? min( uMaxBlur.x, uLens.y * max( d - uLens.z, 0.0 ) ) : - min( uMaxBlur.y, uLens.y * uLens.w * max( - d - uLens.z, 0.0 ) );
}
// Distance for a point of a half-size picture: always the same one of the four pixels it covers. Its middle lies on their shared corner, where an ordinary lookup may land on any of them.
float halfDist( ivec2 at ) { return viewDist( texelFetch( tDepth, min( at * 2, textureSize( tDepth, 0 ) - 1 ), 0 ).x ); }`;

// Full picture to half size, split into what is behind the focus and what is in front of it.
// Each is stored multiplied by its own blur size (alpha), so sharp things never leak into the blur.
// Anything drawn with an alpha of -1 stays sharp at any distance (the notes of a run, see notes.js). Nothing else goes below zero.
export const SPLIT_FRAG = /* glsl */ `
in vec2 vUv;
layout( location = 0 ) out vec4 oFar;
layout( location = 1 ) out vec4 oNear;
uniform sampler2D tColor;
uniform vec2 uTexel;
uniform vec4 uHot; // highlight gain, start, end, the brightest a blurred point may be
${LENS_PARS}
void main() {
	oFar = oNear = vec4( 0.0 );
	for ( int i = 0; i < 4; i ++ ) {
		vec2 uv = vUv + ( vec2( i & 1, i >> 1 ) - 0.5 ) * uTexel;
		vec4 px = texture( tColor, uv );
		vec3 c = min( px.rgb, vec3( 900.0 ) ); if ( ! ( c.r + c.g + c.b >= 0.0 ) ) c = vec3( 0.0 ); // one bad pixel would spread over the whole blur
		float b = blurAt( viewDist( texture( tDepth, uv ).x ) ) * ( 1.0 - clamp( - px.a, 0.0, 1.0 ) );
		float f = max( b, 0.0 ) / max( uMaxBlur.x, 1e-5 ), n = max( - b, 0.0 ) / max( uMaxBlur.y, 1e-5 );
		// a small lamp or glint is far brighter than the picture can hold: give that light back before it is spread over a disc
		float peak = max( c.r, max( c.g, c.b ) );
		c *= 1.0 + uHot.x * smoothstep( uHot.y, uHot.z, peak ) * max( f, n );
		c *= min( 1.0, uHot.w / max( peak, 1e-4 ) ); // or a bright patch turns into a flat white blob
		oFar += vec4( c * f, f );
		oNear += vec4( c * n, n );
	}
	oFar *= 0.25; oNear *= 0.25;
}`;

// Round discs: every sample that is blurred widely enough to reach this pixel adds its light.
export const GATHER_FRAG = /* glsl */ `
in vec2 vUv;
layout( location = 0 ) out vec4 oFar;
layout( location = 1 ) out vec4 oNear;
uniform sampler2D tFar;
uniform sampler2D tNear;
uniform vec2 uTexel;
uniform vec2 uRadius; // largest blur in pixels of this picture, behind and in front
uniform ivec2 uTaps;
uniform vec2 uShape; // brighter rim, squeeze toward the corners
const mat2 TURN = mat2( -0.7373688, 0.6754903, -0.6754903, -0.7373688 );
void main() {
	oFar = oNear = vec4( 0.0 );
	vec2 q = ( vUv - 0.5 ) * vec2( uTexel.y / uTexel.x, 1.0 );
	vec2 shift = q * uShape.y;
	vec4 c = texture( tFar, vUv );
	if ( max( c.a, textureLod( tFar, vUv, 3.0 ).a ) > 0.0008 ) {
		float R = max( c.a * uRadius.x, 2.0 );
		int n = int( clamp( R * R * 0.9, 10.0, float( uTaps.x ) ) );
		float inv = 1.0 / float( n );
		float lod = log2( max( 1.0, R * sqrt( 3.1416 * inv ) ) );
		vec4 sum = c;
		vec2 dir = vec2( 1.0, 0.0 );
		for ( int i = 0; i < n; i ++ ) {
			float r = sqrt( ( float( i ) + 0.5 ) * inv );
			dir = TURN * dir;
			vec2 o = dir * r;
			vec4 s = textureLod( tFar, vUv + o * R * uTexel, lod );
			float w = smoothstep( r * R - 1.6, r * R + 0.4, s.a * uRadius.x );
			w *= 1.0 + uShape.x * smoothstep( 0.72, 0.98, r );
			// off to the side the far rim of the glass cuts the discs into lemons
			vec2 cut = o + shift;
			w *= smoothstep( 1.1, 1.0, length( cut ) );
			sum += s * w;
		}
		oFar = sum * inv;
	}
	vec4 m = texture( tNear, vUv );
	float around = textureLod( tNear, vUv, 3.5 ).a;
	if ( max( m.a, around ) > 0.0008 ) {
		float R = max( max( m.a, min( around * 1.6, 1.0 ) ) * uRadius.y, 1.5 );
		int n = int( clamp( R * R * 0.9, 10.0, float( uTaps.y ) ) );
		float inv = 1.0 / float( n );
		float lod = log2( max( 1.0, R * sqrt( 3.1416 * inv ) * 0.8 ) );
		vec2 dir = vec2( 1.0, 0.0 );
		vec4 sum = vec4( 0.0 );
		for ( int i = 0; i < n; i ++ ) {
			float r = sqrt( ( float( i ) + 0.5 ) * inv );
			dir = TURN * dir;
			vec4 s = textureLod( tNear, vUv + dir * r * R * uTexel, lod );
			float b = s.a * uRadius.y;
			float w = smoothstep( r * R - 1.2, r * R + 0.8, b ) * smoothstep( 0.35, 1.3, b );
			w *= min( R * R / max( b * b, 1.0 ), 4.0 );
			sum += vec4( s.rgb / max( s.a, 1e-4 ), 1.0 ) * w;
		}
		sum *= inv;
		oNear = sum / max( sum.a, 1.0 );
	}
}`;

// Glow: a quarter-size picture, then halves of halves, then back up, each level wider and warmer.
export const BRIGHT_FRAG = /* glsl */ `
in vec2 vUv;
out vec4 oCol;
uniform sampler2D tMap;
uniform vec2 uTexel;
uniform vec2 uKnee; // where the glow starts, and how hard very bright points are held back
void main() {
	vec4 sum = vec4( 0.0 );
	for ( int i = 0; i < 4; i ++ ) {
		vec3 c = texture( tMap, vUv + ( vec2( i & 1, i >> 1 ) - 0.5 ) * 2.0 * uTexel ).rgb;
		if ( ! ( c.r + c.g + c.b >= 0.0 ) ) c = vec3( 0.0 );
		float l = max( c.r, max( c.g, c.b ) );
		c *= smoothstep( 0.4, 1.6, l / uKnee.x ) / ( 1.0 + l * uKnee.y );
		sum += vec4( c, 1.0 );
	}
	oCol = vec4( sum.rgb * 0.25, 1.0 );
}`;

export const DOWN_FRAG = /* glsl */ `
in vec2 vUv;
out vec4 oCol;
uniform sampler2D tMap;
uniform vec2 uTexel;
vec3 at( float x, float y ) { return texture( tMap, vUv + vec2( x, y ) * uTexel ).rgb; }
void main() {
	vec3 c = at( 0.0, 0.0 ) * 0.125;
	c += ( at( -1.0, -1.0 ) + at( 1.0, -1.0 ) + at( -1.0, 1.0 ) + at( 1.0, 1.0 ) ) * 0.125;
	c += ( at( -2.0, 0.0 ) + at( 2.0, 0.0 ) + at( 0.0, -2.0 ) + at( 0.0, 2.0 ) ) * 0.0625;
	c += ( at( -2.0, -2.0 ) + at( 2.0, -2.0 ) + at( -2.0, 2.0 ) + at( 2.0, 2.0 ) ) * 0.03125;
	oCol = vec4( c, 1.0 );
}`;

export const UP_FRAG = /* glsl */ `
in vec2 vUv;
out vec4 oCol;
uniform sampler2D tMap; // this size
uniform sampler2D tWide; // the next size down, already gathered
uniform vec2 uTexel; // of the wide one
uniform vec3 uTint;
void main() {
	vec3 w = texture( tWide, vUv ).rgb * 4.0;
	for ( int i = 0; i < 4; i ++ ) {
		vec2 o = vec2( i & 1, i >> 1 ) * 2.0 - 1.0;
		w += texture( tWide, vUv + o * uTexel ).rgb + texture( tWide, vUv + ( i < 2 ? vec2( o.x, 0.0 ) : vec2( 0.0, o.x ) ) * uTexel ).rgb * 2.0;
	}
	oCol = vec4( texture( tMap, vUv ).rgb + w / 16.0 * uTint, 1.0 );
}`;

// Everything meets here at full size: blur, air, glow, lens shape, one tone map, colour, grain.
export const FINAL_FRAG = /* glsl */ `
in vec2 vUv;
out vec4 oCol;
uniform sampler2D tColor;
uniform sampler2D tFar;
uniform sampler2D tNear;
uniform sampler2D tAir;
uniform sampler2D tGlow;
uniform sampler2D tNoise;
uniform vec2 uTexel; // of the full picture
uniform vec2 uHalf; // of the half-size one
uniform vec2 uSize; // of the screen, pixels
uniform vec2 uGlow; // how much glow is mixed in, how much is added
uniform vec3 uFish; // half the angle along the longer side of the screen, tangent of the same half of the source picture, shape (0 equal angles, 1 stereographic)
uniform vec3 uRing; // radius where the lens edge starts and ends (halves of the longer side), how dark
uniform float uFringe; // colour error toward the edge
uniform float uSharpen;
uniform vec2 uVignette; // strength, roundness
uniform vec3 uWhite; // white balance, multiplies the light
uniform vec3 uLift;
uniform vec3 uGamma;
uniform vec3 uGain;
uniform vec3 uShade; // tint of the shadows
uniform vec3 uShine; // tint of the highlights
uniform vec3 uTone; // contrast about the middle, saturation, how much saturation strong colours lose
uniform vec3 uGrain; // strength, size in pixels, time
uniform float uTime;
${LENS_PARS}

vec2 bend( vec2 p ) {
#ifdef FISHEYE
	// p: -1..1 along the longer side of the screen, the same scale along the shorter. Back from the angle each point of the picture looks at to the flat picture it was drawn on.
	float r = length( p );
	float a = mix( r * uFish.x, 2.0 * atan( r * tan( uFish.x * 0.5 ) ), uFish.z );
	return p * ( tan( min( a, 1.45 ) ) / max( r, 1e-5 ) / uFish.y );
#else
	return p;
#endif
}

vec3 sharpAt( vec2 uv ) { return min( texture( tColor, uv ).rgb, vec3( 900.0 ) ); }

void main() {
	float aspect = uSize.x / uSize.y;
	vec2 unit = aspect > 1.0 ? vec2( 1.0, 1.0 / aspect ) : vec2( aspect, 1.0 );
	vec2 p = ( vUv * 2.0 - 1.0 ) * unit;
	vec2 q = bend( p );
	vec2 uv = q / unit * 0.5 + 0.5;
	float edge = length( p );

#ifdef FISHEYE
	// where the lens squeezes the picture, four samples along the squeeze; red lands a little further out than blue
	vec2 du = dFdx( uv ), dv = dFdy( uv );
	vec2 out1 = ( uv - 0.5 ) * uFringe * edge * edge;
	vec3 a = sharpAt( uv + du * 0.125 + dv * 0.375 ), b = sharpAt( uv - du * 0.375 + dv * 0.125 );
	vec3 c = sharpAt( uv + du * 0.375 - dv * 0.125 ), d = sharpAt( uv - du * 0.125 - dv * 0.375 );
	vec3 col = ( a + b + c + d ) * 0.25;
	col.r = mix( col.r, sharpAt( uv + out1 ).r, step( 1e-5, uFringe ) * 0.75 );
	col.b = mix( col.b, sharpAt( uv - out1 ).b, step( 1e-5, uFringe ) * 0.75 );
#else
	vec3 col = sharpAt( uv );
#endif
	vec3 plain = col;
	if ( uSharpen > 0.0 ) {
		vec3 n = sharpAt( uv + vec2( uTexel.x, 0.0 ) ) + sharpAt( uv - vec2( uTexel.x, 0.0 ) ) + sharpAt( uv + vec2( 0.0, uTexel.y ) ) + sharpAt( uv - vec2( 0.0, uTexel.y ) );
		// held to the range of its neighbours' average, so bright edges never ring
		col = max( col + clamp( ( col - n * 0.25 ) * uSharpen, - col * 0.25, col * 0.25 ), 0.0 );
	}

#ifdef DOF
	// The nearest and the farthest thing within a pixel or so. They differ on an outline, where this pixel is part hand, part background.
	float zN = 1e6, zF = 0.0;
	vec2 atN = uv, atF = uv;
	for ( int i = 0; i < 5; i ++ ) {
		vec2 o = i == 0 ? vec2( 0.0 ) : vec2( i & 1, ( i - 1 ) >> 1 ) * 2.0 - 1.0;
		vec2 at = uv + o * 1.1 * uTexel;
		float z = viewDist( texture( tDepth, at ).x );
		if ( z < zN ) { zN = z; atN = at; }
		if ( z > zF ) { zF = z; atF = at; }
	}
	float fN = smoothstep( 0.35, 1.5, blurAt( zN ) / uHalf.y ), fF = smoothstep( 0.35, 1.5, blurAt( zF ) / uHalf.y );
	vec4 fr = ( texture( tFar, uv + vec2( 0.5, 0.2 ) * uHalf ) + texture( tFar, uv + vec2( -0.5, -0.2 ) * uHalf )
		+ texture( tFar, uv + vec2( -0.2, 0.5 ) * uHalf ) + texture( tFar, uv + vec2( 0.2, -0.5 ) * uHalf ) );
	vec3 soft = fr.rgb / max( fr.a, 1e-5 );
	float have = step( 1e-4, fr.a );
	float front = 1.0; // how much of this pixel the nearer thing covers
	float outline = smoothstep( 0.05, 0.3, fF - fN );
	vec3 even = mix( col, soft, ( fN + fF ) * 0.5 * have );
	if ( outline > 0.0 ) {
		// only the background's share of the pixel is swapped for its blurred self
		vec3 cN = sharpAt( atN ), cF = sharpAt( atF ), way = cN - cF;
		float far2 = dot( way, way );
		front = clamp( dot( plain - cF, way ) / max( far2, 1e-7 ), 0.0, 1.0 );
		float z = viewDist( texture( tDepth, uv ).x );
		front = mix( step( z, ( zN + zF ) * 0.5 ), front, smoothstep( 0.0004, 0.004, far2 / max( dot( cN + cF, cN + cF ), 1e-7 ) ) );
		vec3 parted = mix( mix( cF, soft, fF * have ), mix( cN, soft, fN * have ), front );
		even = mix( even, parted, outline );
	}
	col = mix( even, plain, clamp( - texture( tColor, uv ).a * 2.0, 0.0, 1.0 ) ); // a note is read sharp
	vec4 ne = ( texture( tNear, uv + vec2( 0.6, 0.25 ) * uHalf ) + texture( tNear, uv + vec2( -0.6, -0.25 ) * uHalf )
		+ texture( tNear, uv + vec2( -0.25, 0.6 ) * uHalf ) + texture( tNear, uv + vec2( 0.25, -0.6 ) * uHalf ) ) * 0.25;
	col = col * ( 1.0 - ne.a ) + ne.rgb;
#endif

#if defined( DOF ) && defined( AIR_EDGES )
	// the air picture is half size: take it from whichever side of an outline this pixel is on, and smooth its samples a little
	vec4 airN = vec4( 0.0 ), airF = vec4( 0.0 );
	vec2 sumW = vec2( 1e-4 );
	ivec2 last = textureSize( tAir, 0 ) - 1;
#if AIR_EDGES == 3
	// Haze: four neighbours share the gap between two steps (BEAM_FRAG). These weights are a square exactly two points wide, which gives all four the same say wherever it lies, so no weave is left.
	vec2 at0 = uv / uTexel * 0.5 - 0.5, cell = floor( at0 + 0.5 ), off = at0 - cell;
	for ( int i = 0; i < 9; i ++ ) {
		vec2 o = vec2( i % 3, i / 3 ) - 1.0, at = cell + o;
		vec2 d = mix( vec2( 0.5 ), 0.25 + o * off * 0.5, abs( o ) );
#else
	vec2 at0 = ( uv / uTexel - 0.5 ) * 0.5, cell = floor( at0 );
	for ( int i = 0; i < 4; i ++ ) {
		vec2 at = cell + vec2( i & 1, i >> 1 ), d = 1.0 - abs( at0 - at ) * 0.55;
#endif
		ivec2 t = clamp( ivec2( at ), ivec2( 0 ), last );
		float z = halfDist( t );
		vec4 s = texelFetch( tAir, t, 0 );
		vec2 w = d.x * d.y * exp( - abs( log( z / vec2( zN, zF ) ) ) * 24.0 ) + 1e-4;
		airN += s * w.x; airF += s * w.y; sumW += w;
	}
	vec4 air = mix( airF / sumW.y, airN / sumW.x, mix( 0.5, front, outline ) );
#else
	vec4 air = texture( tAir, uv );
#endif
	col = col * ( 1.0 - air.a ) + air.rgb;
	vec3 glow = texture( tGlow, uv ).rgb;
	col = mix( col, glow, uGlow.x ) + glow * uGlow.y;

	// less light reaches the corners
	vec2 v = mix( p / unit, p, uVignette.y );
	float fall = 1.0 + dot( v, v ) * uVignette.x;
	col *= uWhite / ( fall * fall );

#if TONE == 0
	col = ACESFilmicToneMapping( col );
#elif TONE == 1
	vec3 each = clamp( ( log2( max( col * toneMappingExposure, 1e-10 ) ) + 12.47393 ) / 16.5, 0.0, 1.0 ); each = pow( max( agxDefaultContrastApprox( each ), 0.0 ), vec3( 2.2 ) );
	col = mix( AgXToneMapping( col ), each, 0.62 );
#else
	col = NeutralToneMapping( col );
#endif

	// colour, on the finished picture
	col = sRGBTransferOETF( vec4( col, 1.0 ) ).rgb;
	float l = dot( col, vec3( 0.2126, 0.7152, 0.0722 ) );
	float most = max( col.r, max( col.g, col.b ) ), least = min( col.r, min( col.g, col.b ) );
	col = mix( vec3( l ), col, uTone.y * ( 1.0 - uTone.z * ( most - least ) ) );
	col = mix( col, col * col * ( 3.0 - 2.0 * col ), uTone.x );
	col += uShade * ( 1.0 - l ) * ( 1.0 - l ) + uShine * l * l;
	col = pow( max( col * uGain + uLift * ( 1.0 - col ), 0.0 ), 1.0 / uGamma );

	// film grain: strongest in the darker middle tones, gone in pure black and white
	vec2 gp = gl_FragCoord.xy / ( 256.0 * uGrain.y );
	vec3 g = texture( tNoise, gp + vec2( fract( uTime * 7.13 ), fract( uTime * 11.7 ) ) ).rgb - 0.5;
	l = dot( col, vec3( 0.2126, 0.7152, 0.0722 ) );
	col += mix( vec3( g.g ), g, 0.3 ) * uGrain.x * ( 0.25 + 3.0 * l * ( 1.0 - l ) * ( 1.0 - l * 0.5 ) );

#ifdef FISHEYE
	float ring = smoothstep( uRing.x, uRing.y, edge );
	col *= 1.0 - uRing.z * ring;
#endif
	// half a step of noise hides the steps between the screen's 256 levels
	col += ( texture( tNoise, gl_FragCoord.xy / 256.0 ).rgb - 0.5 ) / 255.0;
	oCol = vec4( clamp( col, 0.0, 1.0 ), 1.0 );
}`;

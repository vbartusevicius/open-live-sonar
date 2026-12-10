export const FAN_VERTEX_SHADER = `#version 300 es
precision highp float;
const vec2 POS[4] = vec2[4](
  vec2(-1.0, -1.0),
  vec2( 1.0, -1.0),
  vec2(-1.0,  1.0),
  vec2( 1.0,  1.0)
);
out vec2 vUv;
void main() {
  vec2 p = POS[gl_VertexID];
  vUv = p * 0.5 + 0.5;
  gl_Position = vec4(p, 0.0, 1.0);
}
`;

export const FAN_FRAGMENT_SHADER = `#version 300 es
precision highp float;
in vec2 vUv;
uniform sampler2D uFanTex;
uniform vec2 uResolution;
uniform vec2 uApex;
uniform float uRadius;
uniform float uHalfAngleRad;
uniform float uCenterAngleRad;
uniform float uInvertY;
uniform float uRangeRings;
uniform float uGridEnabled;
uniform vec3 uOuterBg;
uniform vec3 uFanBg;
uniform vec3 uGridCol;
uniform vec3 uBorderCol;
uniform float uGridStrength;
uniform float uContrastBoost;
uniform float uLightMode;
uniform float uDepthShade;
uniform int uPaletteId;
uniform float uSizeGrayCutoff;
uniform float uGrayFloor;
uniform float uGrayGain;
uniform int uFishCount;
uniform vec4 uFishData[16];
out vec4 fragColor;

vec3 depthBandDark(int band, int palId) {
  if (palId == 1) {
    if (band == 0) return vec3(0.000, 0.800, 1.000);
    if (band == 1) return vec3(0.078, 0.902, 0.753);
    if (band == 2) return vec3(0.071, 0.878, 0.400);
    if (band == 3) return vec3(0.737, 0.878, 0.133);
    return vec3(1.000, 0.525, 0.055);
  }
  if (palId == 2) {
    if (band == 0) return vec3(0.125, 0.698, 1.000);
    if (band == 1) return vec3(0.580, 0.518, 1.000);
    if (band == 2) return vec3(0.957, 0.424, 0.753);
    if (band == 3) return vec3(1.000, 0.361, 0.227);
    return vec3(1.000, 0.141, 0.141);
  }
  if (palId == 3) {
    if (band == 0) return vec3(0.878, 0.973, 1.000);
    if (band == 1) return vec3(0.000, 0.855, 1.000);
    if (band == 2) return vec3(0.094, 0.580, 1.000);
    if (band == 3) return vec3(0.298, 0.384, 1.000);
    return vec3(0.643, 0.267, 1.000);
  }
  if (palId == 4) {
    if (band == 0) return vec3(1.000, 1.000, 1.000);
    if (band == 1) return vec3(0.094, 0.816, 1.000);
    if (band == 2) return vec3(0.737, 0.800, 0.863);
    if (band == 3) return vec3(1.000, 0.769, 0.141);
    return vec3(1.000, 0.424, 0.000);
  }
  if (band == 0) return vec3(0.000, 0.765, 1.000);
  if (band == 1) return vec3(0.180, 0.580, 1.000);
  if (band == 2) return vec3(0.847, 0.910, 0.957);
  if (band == 3) return vec3(1.000, 0.682, 0.071);
  return vec3(1.000, 0.400, 0.000);
}

vec3 depthBandDay(int band, int palId) {
  if (palId == 1) {
    if (band == 0) return vec3(0.008, 0.467, 0.741);
    if (band == 1) return vec3(0.051, 0.580, 0.533);
    if (band == 2) return vec3(0.082, 0.502, 0.239);
    if (band == 3) return vec3(0.518, 0.424, 0.063);
    return vec3(0.573, 0.251, 0.055);
  }
  if (palId == 2) {
    if (band == 0) return vec3(0.114, 0.306, 0.847);
    if (band == 1) return vec3(0.427, 0.157, 0.851);
    if (band == 2) return vec3(0.635, 0.110, 0.431);
    if (band == 3) return vec3(0.761, 0.255, 0.047);
    return vec3(0.725, 0.110, 0.110);
  }
  if (palId == 3) {
    if (band == 0) return vec3(0.031, 0.569, 0.698);
    if (band == 1) return vec3(0.008, 0.424, 0.698);
    if (band == 2) return vec3(0.114, 0.306, 0.847);
    if (band == 3) return vec3(0.263, 0.220, 0.792);
    return vec3(0.420, 0.129, 0.659);
  }
  if (palId == 4) {
    if (band == 0) return vec3(0.059, 0.090, 0.165);
    if (band == 1) return vec3(0.012, 0.412, 0.631);
    if (band == 2) return vec3(0.278, 0.333, 0.412);
    if (band == 3) return vec3(0.631, 0.384, 0.027);
    return vec3(0.486, 0.176, 0.071);
  }
  if (band == 0) return vec3(0.008, 0.467, 0.741);
  if (band == 1) return vec3(0.000, 0.514, 0.561);
  if (band == 2) return vec3(0.200, 0.255, 0.333);
  if (band == 3) return vec3(0.706, 0.325, 0.035);
  return vec3(0.604, 0.204, 0.071);
}

// High-contrast ink-on-white 1-D palette when Depth mode is off in Day mode
vec3 dayEchoInk(float s, int palId) {
  vec3 mid = vec3(0.76, 0.32, 0.04);
  if (palId == 1) mid = vec3(0.06, 0.52, 0.26);
  else if (palId == 2) mid = vec3(0.74, 0.14, 0.12);
  else if (palId == 3) mid = vec3(0.02, 0.42, 0.72);
  else if (palId == 4) mid = vec3(0.18, 0.22, 0.28);
  vec3 tint = mix(vec3(0.92), mid, smoothstep(0.0, 0.55, s));
  return mix(tint, mid * 0.22, smoothstep(0.55, 1.0, s));
}

// Perceptually distinct 5-tier size shaping (prevents RGB clipping so 30 / 45 / 60 / 80+ cm separate clearly).
vec3 applySizeTierDark(vec3 hue, int tier) {
  float lum = dot(hue, vec3(0.299, 0.587, 0.114));
  if (tier == 0) return mix(vec3(lum), hue, 0.45) * 0.22;
  if (tier == 1) return mix(vec3(lum), hue, 0.68) * 0.38;
  if (tier == 2) return mix(vec3(lum), hue, 0.90) * 0.60;
  if (tier == 3) return clamp(hue * 0.98, 0.0, 1.0);
  // Tier 4 (80+ cm trophy): incandescent hot tint clearly brighter than pure 60 cm hue
  vec3 hotLift = mix(hue, vec3(1.0), 0.46);
  return clamp(hotLift * 1.08, 0.0, 1.0);
}

vec3 applySizeTierDay(vec3 ink, int tier) {
  if (tier == 0) return mix(vec3(0.97), ink, 0.16);
  if (tier == 1) return mix(vec3(0.95), ink, 0.36);
  if (tier == 2) return mix(vec3(0.92), ink, 0.66);
  if (tier == 3) return ink * 0.92;
  // Tier 4 (80+ cm trophy): ultra-deep dark ink core clearly darker than pure 60 cm ink
  return ink * 0.32;
}

float texLuma(vec2 uv) {
  vec3 c = texture(uFanTex, clamp(uv, vec2(0.0), vec2(1.0))).rgb;
  return dot(c, vec3(0.299, 0.587, 0.114));
}

void main() {
  vec2 px = vec2(vUv.x * uResolution.x, (1.0 - vUv.y) * uResolution.y);
  float dx = px.x - uApex.x;
  float dy = uInvertY > 0.5 ? (px.y - uApex.y) : (uApex.y - px.y);
  float rPx = length(vec2(dx, dy));
  float rNorm = rPx / max(uRadius, 1.0);
  float theta = atan(dx, dy) - uCenterAngleRad;

  if (rNorm > 1.004 || abs(theta) > uHalfAngleRad + 0.005) {
    fragColor = vec4(uOuterBg, 1.0);
    return;
  }

  float borderDist = min(abs(rNorm - 1.0) * uRadius, abs(abs(theta) - uHalfAngleRad) * rPx);
  float uRange = clamp(rNorm, 0.0, 1.0);
  float vBeam = clamp((theta + uHalfAngleRad) / (2.0 * uHalfAngleRad), 0.0, 1.0);
  vec4 sampleCol = texture(uFanTex, vec2(uRange, vBeam));

  float luma = dot(sampleCol.rgb, vec3(0.299, 0.587, 0.114));
  float floorGate = smoothstep(0.035, 0.15, luma);
  float sizeVal = clamp(pow(max(luma, 0.0), 0.78) * uContrastBoost, 0.0, 1.0);
  // Quantize echo size into 5 distinct perceptual tiers (0=15, 1=30, 2=45, 3=60, 4=80+ cm)
  int sizeTier = int(floor(clamp(sizeVal, 0.0, 0.9999) * 5.0));
  float qSize = (float(sizeTier) + 0.5) / 5.0;
  bool isDay = uLightMode > 0.5;

  vec3 punched;
  if (isDay) {
    punched = dayEchoInk(qSize, uPaletteId);
  } else {
    float qScale = qSize / max(sizeVal, 0.05);
    punched = pow(max(sampleCol.rgb, vec3(0.0)), vec3(0.84)) * uContrastBoost * clamp(qScale, 0.45, 1.45);
    float satLuma = dot(punched, vec3(0.299, 0.587, 0.114));
    punched = clamp(mix(vec3(satLuma), punched, 1.18), 0.0, 1.0);
  }

  // Bivariate Photoshop Multiply: discrete 5-band DepthColor * 5 perceptually separated Size tiers
  if (uDepthShade > 0.5) {
    float bestW = 0.0;
    float bestDepth = 0.88;
    for (int i = 0; i < 16; i++) {
      if (i >= uFishCount) break;
      vec4 fd = uFishData[i];
      float dr = (uRange - fd.x) / max(fd.w, 0.022);
      float db = (vBeam - fd.y) / max(fd.w * 1.25, 0.026);
      float w = exp(-0.5 * (dr * dr + db * db));
      if (w > bestW) {
        bestW = w;
        bestDepth = fd.z;
      }
    }
    float depthFrac = mix(0.88, clamp(bestDepth, 0.0, 1.0), smoothstep(0.10, 0.45, bestW));
    int band = int(floor(clamp(depthFrac, 0.0, 0.9999) * 5.0));
    if (isDay) {
      punched = applySizeTierDay(depthBandDay(band, uPaletteId), sizeTier);
    } else {
      punched = applySizeTierDark(depthBandDark(band, uPaletteId), sizeTier);
    }
  }

  // Min-size grayscale gate using local 9-tap peak dilation so big fish edges never turn gray
  if (uSizeGrayCutoff > 0.001) {
    vec2 stepUv = 2.6 / max(vec2(textureSize(uFanTex, 0)), vec2(1.0));
    float peakLuma = luma;
    peakLuma = max(peakLuma, texLuma(vec2(uRange + stepUv.x, vBeam)));
    peakLuma = max(peakLuma, texLuma(vec2(uRange - stepUv.x, vBeam)));
    peakLuma = max(peakLuma, texLuma(vec2(uRange, vBeam + stepUv.y)));
    peakLuma = max(peakLuma, texLuma(vec2(uRange, vBeam - stepUv.y)));
    peakLuma = max(peakLuma, texLuma(vec2(uRange + stepUv.x, vBeam + stepUv.y)));
    peakLuma = max(peakLuma, texLuma(vec2(uRange - stepUv.x, vBeam - stepUv.y)));
    peakLuma = max(peakLuma, texLuma(vec2(uRange + stepUv.x, vBeam - stepUv.y)));
    peakLuma = max(peakLuma, texLuma(vec2(uRange - stepUv.x, vBeam + stepUv.y)));
    float peakSize = clamp(pow(max(peakLuma, 0.0), 0.88), 0.0, 1.0);
    float colorGate = smoothstep(uSizeGrayCutoff - 0.05, uSizeGrayCutoff + 0.05, peakSize);
    vec3 grayEcho = vec3(clamp(uGrayFloor + qSize * uGrayGain, 0.05, 0.92));
    punched = mix(grayEcho, punched, colorGate);
  }

  vec3 col = mix(uFanBg, punched, sampleCol.a * floorGate);

  if (uGridEnabled > 0.5) {
    float pxPerRing = uRadius / max(uRangeRings, 1.0);
    float ringDistPx = abs(fract(rNorm * uRangeRings + 0.5) - 0.5) * pxPerRing;
    float majorRing = 1.0 - smoothstep(0.55, 1.35, ringDistPx);
    float subRingDistPx = abs(fract(rNorm * uRangeRings * 2.0 + 0.5) - 0.5) * (pxPerRing * 0.5);
    float dash = step(0.45, fract(theta * 28.0));
    float minorRing = (1.0 - smoothstep(0.45, 1.05, subRingDistPx)) * dash * 0.34;

    float azDeg = abs(degrees(theta));
    float azDistPx = min(mod(azDeg, 30.0), 30.0 - mod(azDeg, 30.0)) * (3.14159265 / 180.0) * rPx;
    float azLine = (1.0 - smoothstep(0.5, 1.2, azDistPx)) * 0.72;
    float grid = max(max(majorRing, minorRing * 0.55), azLine * 0.85) * uGridStrength;
    col = mix(col, uGridCol, grid);
  }

  if (borderDist < 1.8) {
    float rim = 1.0 - smoothstep(0.9, 1.8, borderDist);
    col = mix(col, uBorderCol, rim * 0.90);
  }
  fragColor = vec4(col, 1.0);
}
`;

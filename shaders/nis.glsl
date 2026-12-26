// NVIDIA Image Scaling 1.0.3 (NVScaler)
// From https://github.com/NVIDIAGameWorks/NVIDIAImageScaling (NIS_Scaler.h), changed from a compute
// shader to a plain OpenGL 3.3 / WebGL 2 fragment shader.
//
// The MIT License(MIT)
//
// Copyright(c) 2022 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
//
// Permission is hereby granted, free of charge, to any person obtaining a copy of
// this software and associated documentation files(the "Software"), to deal in
// the Software without restriction, including without limitation the rights to
// use, copy, modify, merge, publish, distribute, sublicense, and / or sell copies of
// the Software, and to permit persons to whom the Software is furnished to do so,
// subject to the following conditions :
//
// The above copyright notice and this permission notice shall be included in all
// copies or substantial portions of the Software.
//
// THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
// IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS
// FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.IN NO EVENT SHALL THE AUTHORS OR
// COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER
// IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN
// CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

uniform sampler2D src;
uniform vec2 inSize, outSize;
out vec4 color;
uniform sampler2D coef;             // nis_filters.json: 64 rows of scaling, then 64 of sharpening
const float kDetectRatio=2.0*1127.0/1024.0, kDetectThres=64.0/1024.0, kMinContrastRatio=2.0, kRatioNorm=1.0/8.0;
const float kContrastBoost=1.0, kEps=1.0/255.0, kSharpStartY=0.45, kSharpScaleY=1.0/0.45;
const float kSharpStrengthMin=0.4, kSharpStrengthScale=1.2, kSharpLimitMin=0.14, kSharpLimitScale=0.36;
#define sat(x) clamp(x,0.0,1.0)
float P[36];                        // brightness of the 6 x 6 pixels around this one
float getY(vec3 c){ return dot(c,vec3(0.2126,0.7152,0.0722)); }
#define E(a,b) P[(i+(a)+1)*6+j+(b)+1]
vec4 GetEdgeMap(int i, int j)
{
    float g_0 = abs(E(0,0) + E(0,1) + E(0,2) - E(2,0) - E(2,1) - E(2,2));
    float g_45 = abs(E(1,0) + E(0,0) + E(0,1) - E(2,1) - E(2,2) - E(1,2));
    float g_90 = abs(E(0,0) + E(1,0) + E(2,0) - E(0,2) - E(1,2) - E(2,2));
    float g_135 = abs(E(1,0) + E(2,0) + E(2,1) - E(0,1) - E(0,2) - E(1,2));
    float g_0_90_max = max(g_0, g_90);
    float g_0_90_min = min(g_0, g_90);
    float g_45_135_max = max(g_45, g_135);
    float g_45_135_min = min(g_45, g_135);
    float e_0_90 = 0.0;
    float e_45_135 = 0.0;
    if (g_0_90_max + g_45_135_max == 0.0)
    {
        return vec4(0.0);
    }
    e_0_90 = min(g_0_90_max / (g_0_90_max + g_45_135_max), 1.0);
    e_45_135 = 1.0 - e_0_90;
    bool c_0_90 = (g_0_90_max > (g_0_90_min * kDetectRatio)) && (g_0_90_max > kDetectThres) && (g_0_90_max > g_45_135_min);
    bool c_45_135 = (g_45_135_max > (g_45_135_min * kDetectRatio)) && (g_45_135_max > kDetectThres) && (g_45_135_max > g_0_90_min);
    bool c_g_0_90 = g_0_90_max == g_0;
    bool c_g_45_135 = g_45_135_max == g_45;
    float f_e_0_90 = (c_0_90 && c_45_135) ? e_0_90 : 1.0;
    float f_e_45_135 = (c_0_90 && c_45_135) ? e_45_135 : 1.0;
    float weight_0 = (c_0_90 && c_g_0_90) ? f_e_0_90 : 0.0;
    float weight_90 = (c_0_90 && !c_g_0_90) ? f_e_0_90 : 0.0;
    float weight_45 = (c_45_135 && c_g_45_135) ? f_e_45_135 : 0.0;
    float weight_135 = (c_45_135 && !c_g_45_135) ? f_e_45_135 : 0.0;
    return vec4(weight_0, weight_90, weight_45, weight_135);
}
float CalcLTI(float p0, float p1, float p2, float p3, float p4, float p5, int phase_index)
{
    bool selector = (phase_index <= 64 / 2);
    float sel = selector ? p0 : p3;
    float a_min = min(min(p1, p2), sel);
    float a_max = max(max(p1, p2), sel);
    sel = selector ? p2 : p5;
    float b_min = min(min(p3, p4), sel);
    float b_max = max(max(p3, p4), sel);
    float a_cont = a_max - a_min;
    float b_cont = b_max - b_min;
    float cont_ratio = max(a_cont, b_cont) / (min(a_cont, b_cont) + kEps);
    return (1.0 - sat((cont_ratio - kMinContrastRatio) * kRatioNorm)) * kContrastBoost;
}
vec4 GetInterpEdgeMap(vec4 e00, vec4 e01, vec4 e10, vec4 e11, float phase_frac_x, float phase_frac_y)
{
    vec4 h0 = mix(e00, e01, phase_frac_x);
    vec4 h1 = mix(e10, e11, phase_frac_x);
    return mix(h0, h1, phase_frac_y);
}
float EvalPoly6(float pxl[6], int phase_int)
{
    float y = 0.;
    {
        for (int i = 0; i < 6; ++i)
        {
            y += texelFetch(coef,ivec2(i,phase_int),0).r * pxl[i];
        }
    }
    float y_usm = 0.;
    {
        for (int i = 0; i < 6; ++i)
        {
            y_usm += texelFetch(coef,ivec2(i,phase_int+64),0).r * pxl[i];
        }
    }
    // let's compute a piece-wise ramp based on luma
    float y_scale = 1.0 - sat((y * 1.0 - kSharpStartY) * kSharpScaleY);
    // scale the ramp to sharpen as a function of luma
    float y_sharpness = y_scale * kSharpStrengthScale + kSharpStrengthMin;
    y_usm *= y_sharpness;
    // scale the ramp to limit USM as a function of luma
    float y_sharpness_limit = (y_scale * kSharpLimitScale + kSharpLimitMin) * y;
    y_usm = min(y_sharpness_limit, max(-y_sharpness_limit, y_usm));
    // reduce ringing
    y_usm *= CalcLTI(pxl[0], pxl[1], pxl[2], pxl[3], pxl[4], pxl[5], phase_int);
    return y + y_usm;
}
float FilterNormal(int phase_x_frac_int, int phase_y_frac_int)
{
    float h_acc = 0.0;
    for (int j = 0; j < 6; ++j)
    {
        float v_acc = 0.0;
        for (int i = 0; i < 6; ++i)
        {
            v_acc += P[(i)*6+(j)] * texelFetch(coef,ivec2(i,phase_y_frac_int),0).r;
        }
        h_acc += v_acc * texelFetch(coef,ivec2(j,phase_x_frac_int),0).r;
    }
    // let's return the sum unpacked -> we can accumulate it later
    return h_acc;
}
float AddDirFilters(float phase_x_frac, float phase_y_frac, int phase_x_frac_int, int phase_y_frac_int, vec4 w)
{
    float f = 0.0;
    if (w.x > 0.0)
    {
        // 0 deg filter
        float interp0Deg[6];
        {
                for (int i = 0; i < 6; ++i)
                {
                    interp0Deg[i] = mix(P[(i)*6+(2)], P[(i)*6+(3)], phase_x_frac);
                }
        }
        f += EvalPoly6(interp0Deg, phase_y_frac_int) * w.x;
    }
    if (w.y > 0.0)
    {
        // 90 deg filter
        float interp90Deg[6];
        {
                for (int i = 0; i < 6; ++i)
                {
                    interp90Deg[i] = mix(P[(2)*6+(i)], P[(3)*6+(i)], phase_y_frac);
                }
        }
        f += EvalPoly6(interp90Deg, phase_x_frac_int) * w.y;
    }
    if (w.z > 0.0)
    {
        //45 deg filter
        float pphase_b45 = 0.5 + 0.5 * (phase_x_frac - phase_y_frac);
        float temp_interp45Deg[7];
        temp_interp45Deg[1] = mix(P[(2)*6+(1)], P[(1)*6+(2)], pphase_b45);
        temp_interp45Deg[3] = mix(P[(3)*6+(2)], P[(2)*6+(3)], pphase_b45);
        temp_interp45Deg[5] = mix(P[(4)*6+(3)], P[(3)*6+(4)], pphase_b45);
        {
            pphase_b45 = pphase_b45 - 0.5;
            float a = (pphase_b45 >= 0.) ? P[(0)*6+(2)] : P[(2)*6+(0)];
            float b = (pphase_b45 >= 0.) ? P[(1)*6+(3)] : P[(3)*6+(1)];
            float c = (pphase_b45 >= 0.) ? P[(2)*6+(4)] : P[(4)*6+(2)];
            float d = (pphase_b45 >= 0.) ? P[(3)*6+(5)] : P[(5)*6+(3)];
            temp_interp45Deg[0] = mix(P[(1)*6+(1)], a, abs(pphase_b45));
            temp_interp45Deg[2] = mix(P[(2)*6+(2)], b, abs(pphase_b45));
            temp_interp45Deg[4] = mix(P[(3)*6+(3)], c, abs(pphase_b45));
            temp_interp45Deg[6] = mix(P[(4)*6+(4)], d, abs(pphase_b45));
        }
        float interp45Deg[6];
        float pphase_p45 = phase_x_frac + phase_y_frac;
        if (pphase_p45 >= 1.0)
        {
                for (int i = 0; i < 6; i++)
                {
                    interp45Deg[i] = temp_interp45Deg[i + 1];
                }
            pphase_p45 = pphase_p45 - 1.0;
        }
        else
        {
                for (int i = 0; i < 6; i++)
                {
                    interp45Deg[i] = temp_interp45Deg[i];
                }
        }
        f += EvalPoly6(interp45Deg, int(pphase_p45 * 64.0)) * w.z;
    }
    if (w.w > 0.0)
    {
        //135 deg filter
        float pphase_b135 = 0.5 * (phase_x_frac + phase_y_frac);
        float temp_interp135Deg[7];
        temp_interp135Deg[1] = mix(P[(3)*6+(1)], P[(4)*6+(2)], pphase_b135);
        temp_interp135Deg[3] = mix(P[(2)*6+(2)], P[(3)*6+(3)], pphase_b135);
        temp_interp135Deg[5] = mix(P[(1)*6+(3)], P[(2)*6+(4)], pphase_b135);
        {
            pphase_b135 = pphase_b135 - 0.5;
            float a = (pphase_b135 >= 0.) ? P[(5)*6+(2)] : P[(3)*6+(0)];
            float b = (pphase_b135 >= 0.) ? P[(4)*6+(3)] : P[(2)*6+(1)];
            float c = (pphase_b135 >= 0.) ? P[(3)*6+(4)] : P[(1)*6+(2)];
            float d = (pphase_b135 >= 0.) ? P[(2)*6+(5)] : P[(0)*6+(3)];
            temp_interp135Deg[0] = mix(P[(4)*6+(1)], a, abs(pphase_b135));
            temp_interp135Deg[2] = mix(P[(3)*6+(2)], b, abs(pphase_b135));
            temp_interp135Deg[4] = mix(P[(2)*6+(3)], c, abs(pphase_b135));
            temp_interp135Deg[6] = mix(P[(1)*6+(4)], d, abs(pphase_b135));
        }
        float interp135Deg[6];
        float pphase_p135 = 1.0 + (phase_x_frac - phase_y_frac);
        if (pphase_p135 >= 1.0)
        {
                for (int i = 0; i < 6; ++i)
                {
                    interp135Deg[i] = temp_interp135Deg[i + 1];
                }
            pphase_p135 = pphase_p135 - 1.0;
        }
        else
        {
                for (int i = 0; i < 6; ++i)
                {
                    interp135Deg[i] = temp_interp135Deg[i];
                }
        }
        f += EvalPoly6(interp135Deg, int(pphase_p135 * 64.0)) * w.w;
    }
    return f;
}
void main(){
  vec2 at=gl_FragCoord.xy*inSize/outSize-0.5, whole=floor(at), f=at-whole;
  ivec2 top=ivec2(inSize)-1, phase=ivec2(f*64.0);
  for(int i=0;i<6;i++) for(int j=0;j<6;j++)
    P[i*6+j]=getY(texelFetch(src,clamp(ivec2(whole)+ivec2(j-2,i-2),ivec2(0),top),0).rgb);
  vec4 w=GetInterpEdgeMap(GetEdgeMap(0,0),GetEdgeMap(0,1),GetEdgeMap(1,0),GetEdgeMap(1,1),f.x,f.y);
  float y=FilterNormal(phase.x,phase.y)*(1.0-w.x-w.y-w.z-w.w)+AddDirFilters(f.x,f.y,phase.x,phase.y,w);
  vec3 c=texture(src,gl_FragCoord.xy/outSize).rgb;
  color=vec4(c+y-getY(c),1.0);
}

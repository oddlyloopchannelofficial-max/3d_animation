#!/usr/bin/env python3
"""Original procedural SFX for Ancient Desert Ice (no music, no narration)."""
import numpy as np, wave, struct
SR=48000; DUR=60.0; N=int(SR*DUR)
rng=np.random.default_rng(42)
t=np.arange(N)/SR
L=np.zeros(N); R=np.zeros(N)

def add(sig, start, gain=1.0, pan=0.0):
    i=int(start*SR); j=min(N,i+len(sig)); s=sig[:j-i]*gain
    L[i:j]+=s*np.sqrt((1-pan)/2*2)*0.7071 if False else s*(1-max(pan,0)*0.6)
    R[i:j]+=s*(1-max(-pan,0)*0.6)

def lowpass(x, a):
    y=np.empty_like(x); acc=0.0
    # vectorized approx via cumulative filter using scipy-free lfilter substitute
    from numpy import convolve
    k=int(1/max(a,1e-4)); ker=np.exp(-np.arange(k*4)*a); ker/=ker.sum()
    return convolve(x,ker,mode='same')

def noise_bed(dur, cutoff_a, lfo_hz=0.1, lfo_depth=0.4):
    n=int(dur*SR); x=rng.standard_normal(n)
    y=lowpass(x,cutoff_a); y/= (np.max(np.abs(y))+1e-9)
    tt=np.arange(n)/SR
    env=(1-lfo_depth)+lfo_depth*np.sin(2*np.pi*lfo_hz*tt+rng.uniform(0,6))
    fade=np.minimum(1,np.minimum(tt/1.5,(dur-tt)/1.5))
    return y*env*np.clip(fade,0,1)

def droplet(freq=1800, dur=0.18):
    tt=np.arange(int(dur*SR))/SR
    f=freq*(1-0.55*tt/dur)
    return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-tt*28)*0.9

def thump(dur=0.16, freq=75):
    tt=np.arange(int(dur*SR))/SR
    return (np.sin(2*np.pi*freq*tt)*np.exp(-tt*22)
            + lowpass(rng.standard_normal(len(tt)),0.02)*np.exp(-tt*30)*0.6)

def crack(dur=0.35):
    n=int(dur*SR); x=rng.standard_normal(n)
    # highpass-ish: differentiate
    x=np.diff(x,prepend=0)
    tt=np.arange(n)/SR
    env=np.exp(-tt*14)*(0.5+0.5*np.sin(2*np.pi*37*tt)**2)
    return x*env*0.8

def pour(dur=2.0):
    n=int(dur*SR); x=rng.standard_normal(n)
    y=np.diff(lowpass(x,0.004),prepend=0)  # band-ish hiss
    y/= (np.max(np.abs(y))+1e-9)
    tt=np.arange(n)/SR
    env=np.clip(np.minimum(tt/0.3,(dur-tt)/0.4),0,1)
    bub=0.75+0.25*np.sin(2*np.pi*3.1*tt)*np.sin(2*np.pi*0.7*tt)
    return y*env*bub

def chime_ice(dur=0.7, freq=2600):
    tt=np.arange(int(dur*SR))/SR
    return (np.sin(2*np.pi*freq*tt)+0.4*np.sin(2*np.pi*freq*2.76*tt))*np.exp(-tt*9)*0.5

# Scene 1 (0-7): desert wind + footsteps + melting droplets
add(noise_bed(7.5,0.0006,0.07,0.5),0,0.30)
for i,s in enumerate(np.arange(3.2,6.8,0.62)): add(thump(),s,0.20,(-0.3 if i%2 else 0.3))
for s in [4.6,5.3,5.9,6.5]: add(droplet(rng.uniform(1500,2300)),s,0.16,rng.uniform(-.4,.4))
# Scene 2 (7-15): village ambience + pouring water
add(noise_bed(8.5,0.0009,0.12,0.35),7,0.16)
add(pour(2.6),10.2,0.30,-0.2); add(pour(2.2),12.8,0.26,0.25)
for i,s in enumerate(np.arange(7.6,10.0,0.58)): add(thump(),s,0.13,(-0.3 if i%2 else 0.3))
for s in [11.0,13.6,14.4]: add(droplet(rng.uniform(1200,1800)),s,0.10,rng.uniform(-.4,.4))
# Scene 3 (15-26): gentle night wind, subtle water, crystallization ticks
add(noise_bed(11.5,0.00045,0.05,0.45),15,0.20)
add(pour(3.0),15.6,0.07,0)
for s in np.arange(18.0,25.6,0.55):
    if rng.random()<0.75: add(chime_ice(0.5,rng.uniform(2200,3800)),s+rng.uniform(0,.25),0.055,rng.uniform(-.6,.6))
for s in [20.5,23.0,25.2]: add(crack(0.25),s,0.10,rng.uniform(-.4,.4))
# Scene 4 (26-35): ice cracking, tools, footsteps
add(noise_bed(9.5,0.0007,0.09,0.35),26,0.15)
for s in [28.2,29.4,30.7,31.9]: add(crack(0.4),s,0.34,rng.uniform(-.5,.5)); add(chime_ice(0.8,rng.uniform(1800,2600)),s+0.05,0.10,rng.uniform(-.5,.5))
for i,s in enumerate(np.arange(32.6,34.9,0.58)): add(thump(),s,0.18,(-0.3 if i%2 else 0.3))
# Scene 5 (35-47): underground ambience, footsteps, ice placed
add(noise_bed(12.5,0.00025,0.04,0.3),35,0.22)
for i,s in enumerate(np.arange(35.8,39.4,0.66)): add(thump(0.22,60),s,0.20,(-0.25 if i%2 else 0.25))
for s in [41.0,43.2,45.4]:
    add(thump(0.3,52),s,0.42,0); add(crack(0.3),s+0.03,0.16,0.2); add(chime_ice(0.9,1500),s+0.06,0.08,-0.2)
for s in [38.5,42.0,46.2]: add(droplet(rng.uniform(900,1300),0.3),s,0.09,rng.uniform(-.3,.3))
# Scene 6 (47-55): ice handling, pouring, village
add(noise_bed(8.5,0.0009,0.11,0.35),47,0.16)
add(crack(0.3),48.3,0.20,-0.2); add(chime_ice(0.7,2100),48.4,0.10,0.2)
for i,s in enumerate(np.arange(49.6,52.2,0.6)): add(thump(),s,0.15,(-0.3 if i%2 else 0.3))
add(pour(1.8),52.8,0.30,0.15)
for s in [50.4,51.8,54.2]: add(droplet(rng.uniform(1500,2200)),s,0.12,rng.uniform(-.4,.4))
# Scene 7 (55-60): wind returns, gentle fade
add(noise_bed(5.5,0.0006,0.07,0.45),55,0.26)
for s in [56.2,57.6]: add(droplet(rng.uniform(1600,2100)),s,0.07,rng.uniform(-.3,.3))

# master fades + soft limit + normalize peak -1 dBFS (loudnorm measured later)
fade=np.minimum(1,np.minimum(t/0.4,(DUR-t)/1.2)); L*=fade; R*=fade
peak=max(np.max(np.abs(L)),np.max(np.abs(R)))
g=0.89/peak; L*=g; R*=g
print(f"peak_before={peak:.3f} gain={g:.3f} rms={np.sqrt(np.mean((L**2+R**2)/2)):.4f}")
pcm=np.empty((N,2),dtype=np.int16)
pcm[:,0]=(np.clip(L,-1,1)*32767).astype(np.int16)
pcm[:,1]=(np.clip(R,-1,1)*32767).astype(np.int16)
with wave.open('sfx.wav','wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("wrote sfx.wav")

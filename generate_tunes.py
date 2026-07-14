#!/usr/bin/env python3
"""Generate WAV files of the buzzer beep patterns for preview."""
import wave
import struct
import math
import os

SAMPLE_RATE = 22050
AMP = 0.7

def make_tone(freq, duration_ms):
    """Generate a sine wave tone."""
    n_samples = int(SAMPLE_RATE * duration_ms / 1000)
    samples = []
    for i in range(n_samples):
        t = i / SAMPLE_RATE
        val = AMP * math.sin(2 * math.pi * freq * t)
        samples.append(int(val * 32767))
    return samples

def make_silence(duration_ms):
    """Generate silence."""
    n_samples = int(SAMPLE_RATE * duration_ms / 1000)
    return [0] * n_samples

def save_wav(filename, samples):
    with wave.open(filename, 'w') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes(struct.pack(f'<{len(samples)}h', *samples))
    print(f"  Saved: {filename}")

os.makedirs('/home/human/workspace/automatic-network-failover-wifi-switch/tunes', exist_ok=True)

# Pattern 1: Startup chime (ascending)
print("Generating startup chime...")
s = []
s.extend(make_tone(262, 200))  # C4
s.extend(make_silence(50))
s.extend(make_tone(330, 200))  # E4
s.extend(make_silence(50))
s.extend(make_tone(392, 200))  # G4
s.extend(make_silence(50))
s.extend(make_tone(523, 300))  # C5
save_wav('/home/human/workspace/automatic-network-failover-wifi-switch/tunes/startup.wav', s)

# Pattern 2: Jio DOWN / need hotspot (urgent loop)
print("Generating Jio DOWN alert...")
s = []
s.extend(make_tone(659, 100))  # E5
s.extend(make_silence(50))
s.extend(make_tone(523, 100))  # C5
s.extend(make_silence(50))
s.extend(make_tone(659, 100))
s.extend(make_silence(50))
s.extend(make_tone(523, 150))  # C5
save_wav('/home/human/workspace/automatic-network-failover-wifi-switch/tunes/jio_down.wav', s)

# Pattern 3: Wi-Fi connected (double-beep)
print("Generating Wi-Fi connected...")
s = []
s.extend(make_tone(880, 80))  # A5
s.extend(make_silence(40))
s.extend(make_tone(1100, 120))  # C#6
save_wav('/home/human/workspace/automatic-network-failover-wifi-switch/tunes/wifi_connected.wav', s)

# Pattern 4: Jio BACK (coin-up)
print("Generating Jio back tune...")
s = []
s.extend(make_tone(659, 100))  # E5
s.extend(make_silence(30))
s.extend(make_tone(784, 100))  # G5
s.extend(make_silence(30))
s.extend(make_tone(988, 100))  # B5
s.extend(make_silence(30))
s.extend(make_tone(1175, 250))  # D6
save_wav('/home/human/workspace/automatic-network-failover-wifi-switch/tunes/jio_back.wav', s)

# Pattern 5: Guest hotspot Nokia "Connecting People" style
print("Generating Nokia-inspired guest hotspot tune...")
s = []
s.extend(make_tone(392, 150))  # G4
s.extend(make_silence(60))
s.extend(make_tone(523, 150))  # C5
s.extend(make_silence(60))
s.extend(make_tone(659, 150))  # E5
s.extend(make_silence(60))
s.extend(make_tone(784, 150))  # G5
s.extend(make_silence(60))
s.extend(make_tone(659, 100))  # E5
s.extend(make_silence(50))
s.extend(make_tone(784, 200))  # G5
save_wav('/home/human/workspace/automatic-network-failover-wifi-switch/tunes/nokia_connecting.wav', s)

# Pattern 6: Nokia Classic Ringtone
print("Generating Nokia classic ringtone...")
s = []
s.extend(make_tone(659, 120))  # E5
s.extend(make_silence(40))
s.extend(make_tone(587, 120))  # D5
s.extend(make_silence(40))
s.extend(make_tone(784, 200))  # G5
s.extend(make_silence(60))
s.extend(make_tone(659, 120))  # E5
s.extend(make_silence(40))
s.extend(make_tone(587, 120))  # D5
s.extend(make_silence(40))
s.extend(make_tone(784, 300))  # G5
save_wav('/home/human/workspace/automatic-network-failover-wifi-switch/tunes/nokia_classic.wav', s)

# Pattern 7: Nokia SMS + Connected
print("Generating Nokia SMS+Connected...")
s = []
s.extend(make_tone(523, 80))   # C5
s.extend(make_silence(30))
s.extend(make_tone(659, 80))   # E5
s.extend(make_silence(30))
s.extend(make_tone(784, 80))   # G5
s.extend(make_silence(30))
s.extend(make_tone(1047, 150)) # C6
s.extend(make_silence(80))
s.extend(make_tone(784, 100))  # G5
s.extend(make_silence(50))
s.extend(make_tone(1047, 250)) # C6
save_wav('/home/human/workspace/automatic-network-failover-wifi-switch/tunes/nokia_sms_connected.wav', s)

print("\n✅ All tunes generated in /home/human/workspace/automatic-network-failover-wifi-switch/tunes/")

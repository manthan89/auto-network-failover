#!/usr/bin/env python3
"""Generate WAV files of the most popular Nokia buzzer tunes."""
import wave
import struct
import math
import os

SAMPLE_RATE = 22050
AMP = 0.7

NOTES = {
    'C4': 262, 'CS4': 277, 'D4': 294, 'DS4': 311, 'E4': 330,
    'F4': 349, 'FS4': 370, 'G4': 392, 'GS4': 415, 'A4': 440,
    'AS4': 466, 'B4': 494, 'C5': 523, 'CS5': 554, 'D5': 587,
    'DS5': 622, 'E5': 659, 'F5': 698, 'FS5': 740, 'G5': 784,
    'GS5': 831, 'A5': 880, 'AS5': 932, 'B5': 988, 'C6': 1047,
    'CS6': 1109, 'D6': 1175, 'DS6': 1245, 'E6': 1319,
}

def make_tone(freq, duration_ms):
    n = int(SAMPLE_RATE * duration_ms / 1000)
    return [int(AMP * 32767 * math.sin(2 * math.pi * freq * i / SAMPLE_RATE)) for i in range(n)]

def make_silence(duration_ms):
    n = int(SAMPLE_RATE * duration_ms / 1000)
    return [0] * n

def save_wav(filename, samples):
    with wave.open(filename, 'w') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes(struct.pack(f'<{len(samples)}h', *samples))
    print(f"  Saved: {filename}")

os.makedirs('/home/human/workspace/automatic-network-failover-wifi-switch/tunes', exist_ok=True)

# ============================================================
# 1. NOKIA TUNE (Gran Vals) - THE most iconic Nokia ringtone
#    Source: robsoncouto/arduino-songs verified Arduino code
#    Tempo 180.  8th=167ms  Quarter=333ms  Half=667ms
# ============================================================
print("🎵 Generating: Nokia Tune (Gran Vals) - #1 Most Iconic")
s = []
# E5(8)  D5(8)  FS4(4)  GS4(4)  CS5(8)  B4(8)  D4(4)  E4(4)
# B4(8)  A4(8)  CS4(4)  E4(4)   A4(2)
notes_durs = [
    ('E5', 167), ('D5', 167), ('FS4', 333), ('GS4', 333),
    ('CS5', 167), ('B4', 167), ('D4', 333), ('E4', 333),
    ('B4', 167), ('A4', 167), ('CS4', 333), ('E4', 333),
    ('A4', 667),
]
for note, dur in notes_durs:
    s.extend(make_tone(NOTES[note], int(dur * 0.85)))  # 85% tone
    s.extend(make_silence(int(dur * 0.15)))             # 15% gap
save_wav('/home/human/workspace/automatic-network-failover-wifi-switch/tunes/nokia_tune_gran_vals.wav', s)

# ============================================================
# 2. NOKIA CONNECTING PEOPLE (Ascending jingle)
# ============================================================
print("🎵 Generating: Nokia Connecting People")
s = []
s.extend(make_tone(NOTES['G4'], 150))
s.extend(make_silence(50))
s.extend(make_tone(NOTES['C5'], 150))
s.extend(make_silence(50))
s.extend(make_tone(NOTES['E5'], 150))
s.extend(make_silence(50))
s.extend(make_tone(NOTES['G5'], 150))
s.extend(make_silence(50))
s.extend(make_tone(NOTES['E5'], 100))
s.extend(make_silence(30))
s.extend(make_tone(NOTES['G5'], 200))
save_wav('/home/human/workspace/automatic-network-failover-wifi-switch/tunes/nokia_connecting_people.wav', s)

# ============================================================
# 3. NOKIA SMS / SHORT RING (Classic text message sound)
# ============================================================
print("🎵 Generating: Nokia SMS Alert")
s = []
s.extend(make_tone(NOTES['E5'], 100))
s.extend(make_silence(30))
s.extend(make_tone(NOTES['D5'], 100))
s.extend(make_silence(30))
s.extend(make_tone(NOTES['G4'], 120))
s.extend(make_silence(30))
s.extend(make_tone(NOTES['C5'], 200))
save_wav('/home/human/workspace/automatic-network-failover-wifi-switch/tunes/nokia_sms.wav', s)

# ============================================================
# 4. NOKIA ESPIONAGE (Monochrome Nokia classic)
#    Known from Nokia 3310 era - playful rising sequence
# ============================================================
print("🎵 Generating: Nokia Espionage")
s = []
# Classic Nokia 3310 "Espionage" style - stealthy ascending
notes = [('G4',120), ('C5',120), ('E5',120), ('G5',200),
         ('E5',120), ('C5',120), ('G4',120), ('C5',300)]
for note, dur in notes:
    s.extend(make_tone(NOTES[note], int(dur * 0.85)))
    s.extend(make_silence(int(dur * 0.15)))
save_wav('/home/human/workspace/automatic-network-failover-wifi-switch/tunes/nokia_espionage.wav', s)

# ============================================================
# 5. ALL-STAR BUZZER MIX: Nokia Tune shortened (first phrase only)
#    Perfect for guest hotspot connected notification
# ============================================================
print("🎵 Generating: Nokia Tune (short - for guest hotspot)")
s = []
# First phrase only: E5 D5 FS4 GS4 CS5 B4 D4 E4 - with faster tempo
notes_durs_fast = [
    ('E5', 120), ('D5', 120), ('FS4', 250), ('GS4', 250),
    ('CS5', 120), ('B4', 120), ('D4', 250), ('E4', 400),
]
for note, dur in notes_durs_fast:
    s.extend(make_tone(NOTES[note], int(dur * 0.85)))
    s.extend(make_silence(int(dur * 0.15)))
save_wav('/home/human/workspace/automatic-network-failover-wifi-switch/tunes/nokia_guest_short.wav', s)

print("\n✅ All Nokia tunes generated!")

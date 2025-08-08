import streamlit as st
import numpy as np
import io, wave

st.set_page_config(page_title="Room Tuning Assistant — Certificate Demo", layout="wide")
st.title("Room Tuning Assistant — Certificate Demo")
st.caption("Deterministic demo: generate a synthetic measurement and analyze it. Upload is optional (16-bit mono WAV).")

# ---------------- DSP (NumPy only) ----------------
def log_chirp(sr=44100, f_start=20.0, f_end=20000.0, duration=8.0, fade=0.05):
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    k = duration / np.log(f_end / f_start)
    phase = 2 * np.pi * f_start * k * (np.exp(t / k) - 1.0)
    x = np.sin(phase).astype(np.float32)
    nf = int(fade * sr)
    if nf > 0:
        win = np.ones_like(x)
        win[:nf] = np.linspace(0, 1, nf)
        win[-nf:] = np.linspace(1, 0, nf)
        x *= win
    x /= np.max(np.abs(x)) + 1e-9
    return x

def synth_ir(sr=44100, length_ms=200):
    n = int(sr * (length_ms / 1000.0))
    t = np.arange(n) / sr
    tau = 0.08  # decay time-ish
    h = np.exp(-t / tau).astype(np.float32)
    # add a few early reflections
    for ms, gain in [(0.005, 0.7), (0.012, 0.5), (0.028, 0.4), (0.060, 0.25)]:
        k = int(ms * sr)
        if k < n:
            h[k] += gain
    h /= np.max(np.abs(h)) + 1e-9
    return h

def deconvolve(recorded, reference, eps=1e-8):
    n = max(len(recorded), len(reference))
    N = 1
    while N < n:
        N *= 2
    R = np.fft.rfft(recorded, N)
    X = np.fft.rfft(reference, N)
    H = R / (X + eps)
    ir = np.fft.irfft(H)
    return ir

def mag_spectrum(x, sr):
    N = 1
    while N < len(x):
        N *= 2
    X = np.fft.rfft(x, N)
    freqs = np.fft.rfftfreq(N, 1.0 / sr)
    mag = 20 * np.log10(np.maximum(np.abs(X), 1e-12))
    return freqs, mag

def smooth_frac_oct(freqs, mags_db, fraction=6):
    out = np.zeros_like(mags_db)
    for i, f in enumerate(freqs):
        if f <= 0:
            out[i] = mags_db[i]
            continue
        f_lo = f / (2 ** (1 / (2 * fraction)))
        f_hi = f * (2 ** (1 / (2 * fraction)))
        mask = (freqs >= f_lo) & (freqs <= f_hi)
        out[i] = mags_db[mask].mean() if mask.any() else mags_db[i]
    return out

# ---------------- WAV helpers (no external libs) ----------------
def _float_to_pcm16(x):
    x = np.clip(x, -1.0, 1.0)
    return (x * 32767.0).astype(np.int16)

def write_wav_bytes(x, sr=44100):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)  # 16-bit
        wf.setframerate(sr)
        wf.writeframes(_float_to_pcm16(x).tobytes())
    return buf.getvalue()

def read_wav_bytes(b):
    with wave.open(io.BytesIO(b), "rb") as wf:
        if wf.getnchannels() != 1:
            raise ValueError("Only mono WAV supported in this demo.")
        if wf.getsampwidth() != 2:
            raise ValueError("Only 16-bit PCM WAV supported.")
        sr = wf.getframerate()
        n = wf.getnframes()
        raw = wf.readframes(n)
        data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32767.0
        return data, sr

# ---------------- UI ----------------
with st.sidebar:
    st.header("Controls")
    sr = st.number_input("Sample rate", value=44100, min_value=8000, step=1)
    duration = st.slider("Chirp duration (s)", 2.0, 12.0, 8.0, 0.5)
    fstart, fend = st.slider("Sweep range (Hz)", 20, 20000, (20, 20000))
    st.caption("Use **Generate** for a guaranteed demo. Upload is optional.")

colL, colR = st.columns(2)

with colL:
    st.subheader("1) Generate synthetic measurement")
    if st.button("Generate test signal & analyze"):
        sr_i = int(sr)
        ref = log_chirp(sr=sr_i, f_start=float(fstart), f_end=float(fend), duration=float(duration))
        h = synth_ir(sr=sr_i, length_ms=200)
        recorded = np.convolve(ref, h, mode="full")

        # Deconvolution
        ir = deconvolve(recorded, ref)
        peak = int(np.argmax(np.abs(ir)))
        ir_seg = ir[peak : peak + int(0.1 * sr_i)]
        t_ms = (np.arange(len(ir_seg)) / sr_i * 1000.0).tolist()

        st.markdown("**Impulse Response (first 100 ms from peak)**")
        st.line_chart({"ms": t_ms, "IR": ir_seg.tolist()}, x="ms", y="IR")

        freqs, mag = mag_spectrum(ir, sr_i)
        mag_s = smooth_frac_oct(freqs, mag, fraction=6)
        step = max(1, len(freqs) // 2000)

        st.subheader("Frequency Response (1/6-oct smoothed)")
        st.line_chart({"Hz": freqs[::step].tolist(), "dB": mag_s[::step].tolist()}, x="Hz", y="D B" if False else "dB")

        st.download_button(
            "Download IR.wav",
            data=write_wav_bytes(ir.astype(np.float32), sr_i),
            file_name="IR.wav",
            mime="audio/wav",
        )

        # FR CSV
        csv_lines = ["freq_hz,mag_db"]
        for f, m in zip(freqs[::step], mag_s[::step]):
            csv_lines.append(f"{f},{m}")
        st.download_button(
            "Download FR_1_6_oct.csv",
            data="\n".join(csv_lines),
            file_name="FR_1_6_oct.csv",
            mime="text/csv",
        )

with colR:
    st.subheader("2) Or upload your own WAV (optional)")
    up = st.file_uploader("WAV (16-bit mono)", type=["wav"])
    if up is not None:
        try:
            y, sr_u = read_wav_bytes(up.read())
            st.write(f"Loaded: {len(y)/sr_u:.2f} s @ {sr_u} Hz")
            ref = log_chirp(sr=sr_u, f_start=float(fstart), f_end=float(fend), duration=float(duration))
            ir = deconvolve(y, ref)
            peak = int(np.argmax(np.abs(ir)))
            ir_seg = ir[peak : peak + int(0.1 * sr_u)]
            t_ms = (np.arange(len(ir_seg)) / sr_u * 1000.0).tolist()

            st.markdown("**Impulse Response (first 100 ms from peak)**")
            st.line_chart({"ms": t_ms, "IR": ir_seg.tolist()}, x="ms", y="IR")

            freqs, mag = mag_spectrum(ir, sr_u)
            mag_s = smooth_frac_oct(freqs, mag, fraction=6)
            step = max(1, len(freqs) // 2000)

            st.subheader("Frequency Response (1/6-oct smoothed)")
            st.line_chart({"Hz": freqs[::step].tolist(), "dB": mag_s[::step].tolist()}, x="Hz", y="dB")
        except Exception as e:
            st.error(f"Upload error: {e}")

st.divider()
st.markdown("For your video: click **Generate test signal & analyze**, point out the IR spike and FR curve, and show the downloads. That’s your demo.")

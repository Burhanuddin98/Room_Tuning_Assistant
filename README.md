# Room Tuning Assistant — CS50 Final Project (Certificate Demo)
#### Video Demo: https://youtu.be/JozkUhpC57Q
**Author:** Burhanuddin Ibrahim Sakarwala  
**GitHub:** Burhanuddin98 • **edX:** BoBajeshJohnson  
**Location:** Mumbai, India  
**Recording Date:** 08/08/2024 *(update this to the actual date you record)*

This Streamlit app demonstrates the room-analysis flow without fragile audio libraries. It generates a log chirp, uses a synthetic room impulse response (IR) to simulate a recording, then **deconvolves** and plots the **Impulse Response** and **Frequency Response**. It also supports uploading a 16‑bit mono WAV if you want to show a real capture, but the “Generate” path is the fastest and most reliable for the video.

---

## Features
- One-click **Generate & Analyze** demo (deterministic).
- **IR plot** (first 100 ms from the direct peak).
- **FR plot** (with 1/6‑octave smoothing for readability).
- **Exports**: IR.wav and FR_1_6_oct.csv.
- Minimal dependencies: **NumPy + Streamlit** only, so it runs cleanly on Windows/macOS/Linux.

---

## How to Run
```bash
python -m venv venv
# Windows: venv\Scripts\activate
# macOS/Linux: source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```
Then click **Generate test signal & analyze**. You should see the IR spike and a reasonable FR curve. Show the downloads; that’s the demo.

---

## File List
- `app.py` — Streamlit UI + DSP (NumPy only).
- `requirements.txt` — Streamlit + NumPy.
- `RUN_WINDOWS.bat` — convenience launcher for Windows.

---

## Design Choices
- **Portability first.** Real WAV I/O libs can be flaky on Windows; this keeps it deterministic and portable.
- **Transparent math.** DSP is kept short and readable (log chirp, FFT deconvolution, FR magnitude, fractional‑octave smoothing).
- **Education over complexity.** It’s a sandbox to explain IR/FR clearly, not a full auto‑EQ product.

**Future work ideas:**
- True WAV import/export pipeline with mic calibration.
- Multi‑point averaging, windowing options.
- Filter export (FIR/biquads) and validation plots.

---

## Academic Honesty
I used ChatGPT to help scaffold boilerplate and this README. Core logic and understanding are mine. This note acknowledges AI assistance per CS50’s policy.

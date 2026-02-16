# BehindYou - Privacy Monitor

BehindYou is an intelligent privacy protection application that detects when someone is behind you and automatically blurs the screen and pauses your media.

## Features

- **Intelligent Face Detection**: Uses OpenCV Haar Cascades to detect faces.
- **Privacy Shield**: Instantly covers the screen with a customizable overlay (color, opacity).
- **Auto-Pause**: Simulates media key presses to pause video/music when an intruder is detected.
- **Sensitivity Modes**:
  - **Office Mode**: Strict detection for close-range monitoring (reduces false positives).
  - **Smart Mode (Cafe)**: Intelligent detection that checks if the person is looking at the screen (Gaze Detection) to ignore passersby.
- **Confidence Scoring**: Advanced smoothing algorithm to prevent flickering (requires multiple frames of detection).
- **Global Hotkey**: Toggle monitoring with `Ctrl+Shift+P`.
- **Multi-Language Support**: Arabic and English interface.
- **Simulation Mode**: Test the privacy features without an actual intruder.

## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/bareqmaher-arch/BehindYou.git
   cd BehindYou
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the application:
   ```bash
   python privacy_shield.py
   ```

## Usage

1. Launch the application.
2. Select your webcam from the dropdown.
3. Choose your preferred language (AR/EN).
4. Adjust sensitivity mode (Office/Cafe).
5. Click **Start Program**.
6. The application will run in the background. Use the Status Window to monitor detection or use `Ctrl+Shift+P` to pause/resume.

## Dependencies

- opencv-python
- keyboard
- pyautogui
- pygrabber
- comtypes
- pillow

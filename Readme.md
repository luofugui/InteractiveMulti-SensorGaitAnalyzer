# Interactive Multi-Sensor Gait Analyzer

This is an interactive multi-sensor visualization and analysis tool based on Python. It is used for synchronized playback and analysis of various sensor data (including accelerometer, gyroscope, orientation, gravity), microphone audio, and camera video frames collected from a smartphone.

## Demo Video

We tested four scenarios. The testing [note](https://docs.google.com/document/d/1qhJs5MMBbzIZ3mfx8FmZ6rXmNf9stO7NF_swqMr9B_Q/edit?usp=sharing) and important considerations are documented in [Google Drive](https://drive.google.com/drive/folders/1L3fWDAN-xqh950dO2uavPVN3kWTC4mrQ?usp=drive_link).

- **On Carpet**
  - [Barefoot](https://drive.google.com/file/d/1RGJ1jmwS1iObl7AwimuGDHcvswM_oBqR/view?usp=sharing)
  - [With Shoes On](https://drive.google.com/file/d/1Z1Xicx7cu1g9cG93AhBN7uCAjiOzQiiN/view?usp=drive_link)

- **On Floor**
  - [Barefoot](https://drive.google.com/file/d/1sv5Chy712kraFnov4zSlvla2kluq2m7G/view?usp=drive_link)
  - [With Shoes On](https://drive.google.com/file/d/1TWTCRhXNf8AKH8RfdGhb0qoibHLTe-5E/view?usp=sharing)

## Instructions

### 1. Data Collection Preparation
First, download the [**Sensor Logger**](https://www.tszheichoi.com/sensorlogger) app on your iPhone or Android device.

Open the app and make sure to enable the following sensors:
*   **Accelerometer**
*   **Gravity**
*   **Gyroscope**
*   **Orientation**
*   **Microphone**
*   **Vision / Camera**

> **Note:** Please set the sampling rate of all the above sensors to **MAX** to ensure the accuracy of data alignment.

### 2. Record Data
*   When ready, tap **Start Recording** in the app.
*   Record about **20 to 30 seconds** of sensor data (for example, while walking).
*   Stop recording when finished.

### 3. Export and Organize Data
*   In the app's data history list, select the just-recorded data and export/upload it.
*   Send the exported data package (usually a ZIP file) to your computer and extract it.
*   Make sure the extracted folder contains the following files required for running the program, and place them in the **same directory** as `test.py`:
    *   `Accelerometer.csv`
    *   `Gravity.csv`
    *   `Gyroscope.csv`
    *   `Orientation.csv`
    *   `Microphone.wav`
    *   `Camera/` (a folder containing a sequence of `.jpg` images)

> **Format Conversion Tip:** If the Sensor Logger exports the microphone data as `.mp4` (such as `Microphone.mp4`), since the program requires a `.wav` file, please use the `ffmpeg` tool in the command line to convert it. The conversion command is:
> ```bash
> ffmpeg -i Microphone.mp4 -vn -acodec pcm_s16le -ar 48000 -ac 1 Microphone.wav
> ```

### 4. Python Environment Setup

1. Create a virtual environment in the project root directory:
   ```bash
   python3 -m venv .venv
   ```
2. Activate the virtual environment:
   - macOS/Linux:
     ```bash
     source .venv/bin/activate
     ```
   - Windows:
     ```cmd
     .venv\Scripts\activate
     ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

This will ensure your environment matches the developer's setup.

### 5. Run the Program
Before running the program, make sure you have installed the required dependencies in your Python environment:
```bash
pip install pandas numpy matplotlib scipy sounddevice Pillow
```
Then run the program in the terminal:
```bash
python test.py
```

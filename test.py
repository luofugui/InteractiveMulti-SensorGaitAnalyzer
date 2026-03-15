import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.widgets import Button
import matplotlib.animation as animation
import matplotlib.gridspec as gridspec
from scipy.io import wavfile
import sounddevice as sd
import time
import os
import glob
from PIL import Image

class InteractiveGaitAnalyzer:
    def __init__(self):
        # A fixed delay (in seconds) can be fine-tuned here if time alignment is off
        self.TIME_OFFSET = 0.5  
        
        # State variables for playback and cursor tracking
        self.is_playing = False
        self.current_time = 0.0
        self.play_start_real_time = 0.0
        self.play_start_data_time = 0.0
        
        self.load_data()
        self.load_image_sequence()
        self.setup_ui()
        
    def load_data(self):
        print("--------------------------------------------------")
        print("Loading sensor data, please wait...")
        
        # Helper function to sort and drop duplicate timestamps to prevent interpolation errors
        def clean_df(df):
            return df.sort_values('seconds_elapsed').drop_duplicates(subset=['seconds_elapsed'])
            
        self.accel_df = clean_df(pd.read_csv('Accelerometer.csv'))
        self.gyro_df = clean_df(pd.read_csv('Gyroscope.csv'))
        self.orient_df = clean_df(pd.read_csv('Orientation.csv'))
        self.gravity_df = clean_df(pd.read_csv('Gravity.csv'))
        
        # Key: Extract absolute system base timestamp (t0), a 19-digit nanosecond value
        self.t0_ns = self.accel_df['time'].iloc[0]
        print(f"DEBUG: System T0 (from CSV, Nanoseconds): {self.t0_ns}")
        
        self.sample_rate, audio_data = wavfile.read('Microphone.wav')
        if len(audio_data.shape) > 1:
            self.audio_data = audio_data[:, 0]
        else:
            self.audio_data = audio_data
            
        # Audio normalization: convert int16 to float32 and scale to [-1.0, 1.0]
        if self.audio_data.dtype != np.float32:
            self.audio_data = self.audio_data.astype(np.float32)
            max_val = np.max(np.abs(self.audio_data))
            if max_val > 0:
                self.audio_data = self.audio_data / max_val
                
        # Build audio timeline with hardware delay offset applied
        self.time_wav = np.linspace(0, len(self.audio_data) / self.sample_rate, num=len(self.audio_data)) + self.TIME_OFFSET
        
        # Downsample plotting data to drastically reduce UI rendering load
        self.plot_audio_data = self.audio_data[::10]
        self.plot_time_wav = self.time_wav[::10]

    def load_image_sequence(self):
        print("Loading image sequence index...")
        self.image_paths = []
        self.image_timestamps = []
        self.has_images = False
        
        img_files = glob.glob(os.path.join('Camera', '*.jpg'))
        if not img_files:
            print("Warning: No images found in 'Camera' folder. Video frame will be blank.")
            return
            
        for path in img_files:
            filename = os.path.basename(path)
            try:
                # Parse pure numeric filename (e.g., 1773514001092.jpg)
                ts_str = os.path.splitext(filename)[0]
                ts_ms = int(ts_str) # Parsed as milliseconds
                
                # Ultimate fix: Multiply millisecond timestamp by 1,000,000 to "upgrade" to nanoseconds
                ts_ns = ts_ms * 1_000_000
                
                self.image_paths.append(path)
                self.image_timestamps.append(ts_ns) 
            except ValueError:
                print(f"Skipping image with non-numeric timestamp filename: {filename}")
                continue
                
        if self.image_timestamps:
            # Sort images by timestamp to enable binary search mapping
            sorted_indices = np.argsort(self.image_timestamps)
            self.image_timestamps = np.array(self.image_timestamps)[sorted_indices]
            self.image_paths = [self.image_paths[i] for i in sorted_indices]
            self.has_images = True
            print(f"Successfully indexed {len(self.image_paths)} image frames.")
            print(f"DEBUG: Image Time Range (Converted to Nanoseconds): {self.image_timestamps[0]} -> {self.image_timestamps[-1]}")
            print("--------------------------------------------------")

    def setup_ui(self):
        self.fig = plt.figure(figsize=(16, 10))
        self.fig.canvas.manager.set_window_title('Interactive Multi-Sensor Gait Analyzer (with CV)')
        
        # GridSpec layout: Left side for waveforms (width 3), Right side for video frame (width 1)
        gs = gridspec.GridSpec(5, 2, width_ratios=[3, 1], wspace=0.1, hspace=0.3, top=0.90, bottom=0.08)
        
        self.axs = []
        for i in range(5):
            ax = self.fig.add_subplot(gs[i, 0], sharex=self.axs[0] if i > 0 else None)
            self.axs.append(ax)
            
        self.ax_img = self.fig.add_subplot(gs[:, 1])
        self.ax_img.axis('off') 
        self.ax_img.set_title("Synchronized Camera Frame", fontweight='bold')
        self.img_plot = None 
        
        self.axs[0].plot(self.plot_time_wav, self.plot_audio_data, color='#1f77b4', linewidth=0.5)
        self.axs[0].set_ylabel('Audio\nAmplitude')
        
        self.axs[1].plot(self.accel_df['seconds_elapsed'], self.accel_df['x'], label='X', color='#ff7f0e', alpha=0.6)
        self.axs[1].plot(self.accel_df['seconds_elapsed'], self.accel_df['y'], label='Y', color='#2ca02c', alpha=0.6)
        self.axs[1].plot(self.accel_df['seconds_elapsed'], self.accel_df['z'], label='Z', color='#d62728', alpha=0.9)
        self.axs[1].set_ylabel('Accel\n(m/s²)')
        self.axs[1].legend(loc='upper right', fontsize='small')
        
        self.axs[2].plot(self.gyro_df['seconds_elapsed'], self.gyro_df['x'], label='X', color='#ff7f0e', alpha=0.6)
        self.axs[2].plot(self.gyro_df['seconds_elapsed'], self.gyro_df['y'], label='Y', color='#2ca02c', alpha=0.6)
        self.axs[2].plot(self.gyro_df['seconds_elapsed'], self.gyro_df['z'], label='Z', color='#d62728', alpha=0.9)
        self.axs[2].set_ylabel('Gyro\n(rad/s)')
        self.axs[2].legend(loc='upper right', fontsize='small')
        
        if 'pitch' in self.orient_df.columns:
            self.axs[3].plot(self.orient_df['seconds_elapsed'], self.orient_df['pitch'], label='Pitch', color='#1f77b4')
            self.axs[3].plot(self.orient_df['seconds_elapsed'], self.orient_df['roll'], label='Roll', color='#ff7f0e')
            self.axs[3].plot(self.orient_df['seconds_elapsed'], self.orient_df['yaw'], label='Yaw', color='#2ca02c')
            self.axs[3].legend(loc='upper right', fontsize='small')
        self.axs[3].set_ylabel('Attitude\n(rad)')
        
        self.axs[4].plot(self.gravity_df['seconds_elapsed'], self.gravity_df['x'], label='X', color='#ff7f0e', alpha=0.6)
        self.axs[4].plot(self.gravity_df['seconds_elapsed'], self.gravity_df['y'], label='Y', color='#2ca02c', alpha=0.6)
        self.axs[4].plot(self.gravity_df['seconds_elapsed'], self.gravity_df['z'], label='Z', color='#d62728', alpha=0.9)
        self.axs[4].set_ylabel('Gravity\n(m/s²)')
        self.axs[4].set_xlabel('Time (Seconds)')
        self.axs[4].legend(loc='upper right', fontsize='small')

        # Core Modification 1: Keep only one global unified cursor (thin red dashed line)
        self.cursor_lines = [ax.axvline(0, color='red', linestyle='--', linewidth=1.0, alpha=0.0) for ax in self.axs] 
        
        # Initialize tooltip boxes for each subplot
        self.cursor_texts = []
        for ax in self.axs:
            txt = ax.text(0.01, 0.90, '', transform=ax.transAxes, verticalalignment='top', fontsize=9,
                          bbox=dict(boxstyle='round', facecolor='white', alpha=0.8, edgecolor='gray'), zorder=5)
            self.cursor_texts.append(txt)

        self.ax_btn = plt.axes([0.65, 0.93, 0.1, 0.04])
        self.btn_play = Button(self.ax_btn, 'Play / Pause', color='lightgoldenrodyellow', hovercolor='0.975')
        self.btn_play.on_clicked(self.toggle_play)

        self.fig.canvas.mpl_connect('button_press_event', self.on_click)
        self.ani = animation.FuncAnimation(self.fig, self.update_playback, interval=50, blit=False, cache_frame_data=False)
        
        if self.has_images:
            self.update_video_frame(0.0)
            
        plt.show()

    def update_video_frame(self, t):
        if not self.has_images:
            return
            
        target_ns = self.t0_ns + int(t * 1e9)
        # Nearest-neighbor search between two nanosecond arrays for extreme precision
        idx = np.argmin(np.abs(self.image_timestamps - target_ns))
        best_img_path = self.image_paths[idx]
        
        try:
            img = Image.open(best_img_path)
            # Rotate image to correct smartphone sensor orientation
            img_rotated = img.transpose(Image.ROTATE_270)
            
            if self.img_plot is None:
                self.img_plot = self.ax_img.imshow(img_rotated)
            else:
                self.img_plot.set_data(img_rotated)
        except Exception as e:
            pass

    def on_click(self, event):
        # If clicked within the plot area
        if event.inaxes in self.axs:
            self.current_time = event.xdata
            
            # Auto-pause playback when clicking on the plot
            if self.is_playing:
                self.is_playing = False
                sd.stop()
            
            # Core Modification 2: Move the global cursor to the clicked position and display it
            for line in self.cursor_lines:
                line.set_xdata([self.current_time])
                line.set_alpha(1.0)
                
            self.update_data_display(self.current_time)
            self.update_video_frame(self.current_time) 
            self.fig.canvas.draw_idle()

    def update_data_display(self, t):
        try:
            # Peak search window for audio: find max amplitude within +/- 10ms
            window_size = int(0.01 * self.sample_rate) 
            start_idx = int((t - self.TIME_OFFSET) * self.sample_rate)
            idx_min = max(0, start_idx - window_size)
            idx_max = min(len(self.audio_data), start_idx + window_size)
            
            if idx_max > idx_min:
                audio_val = np.max(np.abs(self.audio_data[idx_min:idx_max]))
            else:
                audio_val = 0.0
                
            self.cursor_texts[0].set_text(f"T: {t:.5f} s\nAmp: {audio_val:.5f}")

            # Linear interpolation for high-frequency IMU tracking
            acc_x = np.interp(t, self.accel_df['seconds_elapsed'].values, self.accel_df['x'].values)
            acc_y = np.interp(t, self.accel_df['seconds_elapsed'].values, self.accel_df['y'].values)
            acc_z = np.interp(t, self.accel_df['seconds_elapsed'].values, self.accel_df['z'].values)
            self.cursor_texts[1].set_text(f"T: {t:.5f} s\nX: {acc_x:.5f} | Y: {acc_y:.5f} | Z: {acc_z:.5f}")

            gyr_x = np.interp(t, self.gyro_df['seconds_elapsed'].values, self.gyro_df['x'].values)
            gyr_y = np.interp(t, self.gyro_df['seconds_elapsed'].values, self.gyro_df['y'].values)
            gyr_z = np.interp(t, self.gyro_df['seconds_elapsed'].values, self.gyro_df['z'].values)
            self.cursor_texts[2].set_text(f"T: {t:.5f} s\nX: {gyr_x:.5f} | Y: {gyr_y:.5f} | Z: {gyr_z:.2f}")

            if 'pitch' in self.orient_df.columns:
                pitch = np.interp(t, self.orient_df['seconds_elapsed'].values, self.orient_df['pitch'].values)
                roll = np.interp(t, self.orient_df['seconds_elapsed'].values, self.orient_df['roll'].values)
                yaw = np.interp(t, self.orient_df['seconds_elapsed'].values, self.orient_df['yaw'].values)
                self.cursor_texts[3].set_text(f"T: {t:.5f} s\nPitch: {pitch:.5f} | Roll: {roll:.5f} | Yaw: {yaw:.2f}")

            grav_x = np.interp(t, self.gravity_df['seconds_elapsed'].values, self.gravity_df['x'].values)
            grav_y = np.interp(t, self.gravity_df['seconds_elapsed'].values, self.gravity_df['y'].values)
            grav_z = np.interp(t, self.gravity_df['seconds_elapsed'].values, self.gravity_df['z'].values)
            self.cursor_texts[4].set_text(f"T: {t:.5f} s\nX: {grav_x:.5f} | Y: {grav_y:.5f} | Z: {grav_z:.5f}")
            
        except Exception as e:
            pass

    def toggle_play(self, event):
        if self.is_playing:
            # Pause logic
            self.is_playing = False
            sd.stop()
        else:
            # Playback logic: start from current_time
            self.is_playing = True
            self.play_start_real_time = time.time()
            self.play_start_data_time = self.current_time
            
            # Ensure cursor is visible
            for line in self.cursor_lines:
                line.set_alpha(1.0)
                
            start_idx = int((self.current_time - self.TIME_OFFSET) * self.sample_rate)
            start_idx = max(0, min(start_idx, len(self.audio_data) - 1))
            
            sd.play(self.audio_data[start_idx:], samplerate=self.sample_rate)

    def update_playback(self, frame):
        if self.is_playing:
            elapsed_real_time = time.time() - self.play_start_real_time
            current_play_time = self.play_start_data_time + elapsed_real_time
            
            max_audio_time = self.TIME_OFFSET + (len(self.audio_data) / self.sample_rate)
            if current_play_time >= max_audio_time:
                # Playback ended, stop cursor at the end
                self.is_playing = False
                sd.stop()
                self.current_time = max_audio_time
                for line in self.cursor_lines:
                    line.set_xdata([self.current_time])
                self.update_data_display(self.current_time)
                self.fig.canvas.draw_idle()
                return
            
            # Update internal current time
            self.current_time = current_play_time
            
            # Move global cursor
            for line in self.cursor_lines:
                line.set_xdata([current_play_time])
                
            # Auto-scroll canvas
            xlim = self.axs[0].get_xlim()
            if current_play_time > xlim[1]:
                window_width = xlim[1] - xlim[0]
                for ax in self.axs:
                    ax.set_xlim(current_play_time, current_play_time + window_width)
                    
            # Core Modification 3: Synchronize tooltip data and photo in real-time during playback!
            self.update_data_display(current_play_time)
            self.update_video_frame(current_play_time)
            
            self.fig.canvas.draw_idle()

if __name__ == '__main__':
    app = InteractiveGaitAnalyzer()
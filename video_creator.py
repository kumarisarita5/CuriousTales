import os
from typing import List, Dict, Any, Optional
from moviepy.editor import *
from moviepy.audio.AudioClip import AudioArrayClip
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import textwrap
from config import config

class YouTubeShortsCreator:
    def __init__(self):
        self.video_config = config["video"]
        self.temp_dir = "temp_assets"
        os.makedirs(self.temp_dir, exist_ok=True)
    
    def create_background(self, duration: float, 
                         background_type: str = "gradient") -> VideoClip:
        """Create animated background for the video"""

        width, height = self.video_config.width, self.video_config.height

        if background_type == "gradient":
            # Create animated gradient background
            def make_gradient_frame(t):
                # Create gradient that shifts colors over time
                gradient = np.zeros((height, width, 3), dtype=np.uint8)
                
                # Animated color shift
                r_shift = int(50 * (1 + np.sin(t * 0.5)))
                g_shift = int(30 * (1 + np.cos(t * 0.3)))
                b_shift = int(70 * (1 + np.sin(t * 0.7)))
                
                for y in range(height):
                    factor = y / height
                    gradient[y, :, 0] = int(20 + factor * (40 + r_shift))   # Red
                    gradient[y, :, 1] = int(10 + factor * (25 + g_shift))   # Green  
                    gradient[y, :, 2] = int(40 + factor * (80 + b_shift))   # Blue
                
                return gradient
            
            background = VideoClip(make_gradient_frame, duration=duration)

        elif background_type == "particles":
            # Create particle effect background
            def make_particle_frame(t):
                frame = np.zeros((height, width, 3), dtype=np.uint8)
                frame[:, :] = [15, 15, 25]  # Dark blue base
                
                # Add moving particles
                num_particles = 50
                for i in range(num_particles):
                    x = int((width * (i * 0.618034 + t * 0.1)) % width)
                    y = int((height * (i * 0.314159 + t * 0.05)) % height)
                    
                    # Draw particle
                    try:
                        frame[max(0, y-2):min(height, y+3), 
                              max(0, x-2):min(width, x+3)] = [100, 150, 255]
                    except:
                        pass
                
                return frame
            
            background = VideoClip(make_particle_frame, duration=duration)
        
        else:  # solid color
            color = [20, 25, 40]  # Dark blue
            background = ColorClip(
                size=(width, height), 
                color=color, 
                duration=duration
            )
        
        return background
    
    def _get_default_font(self, font_size: int):
        """Get a default font that works on Windows"""
        try:
            # Try to load a system font
            font_paths = [
                "C:/Windows/Fonts/arial.ttf",
                "C:/Windows/Fonts/calibri.ttf", 
                "C:/Windows/Fonts/tahoma.ttf",
                "C:/Windows/Fonts/verdana.ttf"
            ]
            
            for font_path in font_paths:
                if os.path.exists(font_path):
                    return ImageFont.truetype(font_path, font_size)
            
            # Fallback to default font
            return ImageFont.load_default()
            
        except Exception:
            # Ultimate fallback
            return ImageFont.load_default()
    
    def create_text_image(self, text: str, font_size: int = 48, 
                         text_color: tuple = (255, 255, 255),
                         stroke_color: tuple = (0, 0, 0),
                         stroke_width: int = 2,
                         max_width: int = 900) -> Image.Image:
        """Create text image using PIL instead of MoviePy TextClip"""
        
        # Wrap text for better readability
        wrapped_text = textwrap.fill(text, width=30)
        lines = wrapped_text.split('\n')
        
        # Get font
        font = self._get_default_font(font_size)
        
        # Calculate text dimensions
        temp_img = Image.new('RGB', (1, 1))
        temp_draw = ImageDraw.Draw(temp_img)
        
        line_heights = []
        line_widths = []
        
        for line in lines:
            bbox = temp_draw.textbbox((0, 0), line, font=font)
            line_widths.append(bbox[2] - bbox[0])
            line_heights.append(bbox[3] - bbox[1])
        
        # Calculate total dimensions
        text_width = min(max(line_widths) + stroke_width * 4, max_width)
        text_height = sum(line_heights) + len(lines) * 10 + stroke_width * 4
        
        # Create image with transparent background
        img = Image.new('RGBA', (text_width, text_height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        
        # Draw text with stroke
        y_offset = stroke_width * 2
        for line in lines:
            bbox = draw.textbbox((0, 0), line, font=font)
            line_width = bbox[2] - bbox[0]
            x_offset = (text_width - line_width) // 2
            
            # Draw stroke
            if stroke_width > 0:
                for dx in range(-stroke_width, stroke_width + 1):
                    for dy in range(-stroke_width, stroke_width + 1):
                        if dx*dx + dy*dy <= stroke_width*stroke_width:
                            draw.text((x_offset + dx, y_offset + dy), line, 
                                    font=font, fill=stroke_color)
            
            # Draw main text
            draw.text((x_offset, y_offset), line, font=font, fill=text_color)
            y_offset += bbox[3] - bbox[1] + 10
        
        return img
    
    def create_text_clip(self, text: str, duration: float, 
                        start_time: float = 0, font_size: Optional[int] = None) -> ImageClip:
        """Create text clip using PIL-generated images instead of MoviePy TextClip"""
        
        if font_size is None:
            font_size = self.video_config.font_size
        
        try:
            print(f"🔤 Creating text clip: '{text[:30]}...'")
            
            # Create text image using PIL
            text_img = self.create_text_image(
                text=text,
                font_size=font_size,
                text_color=(255, 255, 255),  # White text
                stroke_color=(0, 0, 0),      # Black stroke
                stroke_width=3,
                max_width=int(self.video_config.width * 0.9)
            )
            
            # Convert PIL image to numpy array
            text_array = np.array(text_img)
            
            # Create ImageClip from the array
            txt_clip = ImageClip(text_array, duration=duration).set_start(start_time)
            
            # Position text in center
            txt_clip = txt_clip.set_position('center')
            
            # Add fade in/out effects
            if duration > 1:
                txt_clip = txt_clip.fadein(0.5).fadeout(0.5)
            
            print(f"✅ Text clip created successfully")
            return txt_clip
            
        except Exception as e:
            print(f"❌ Error creating text clip: {e}")
            # Fallback: create a simple colored rectangle as placeholder
            placeholder = ColorClip(
                size=(400, 100), 
                color=(100, 100, 100), 
                duration=duration
            ).set_start(start_time).set_position('center')
            return placeholder
    
    def create_combined_audio_track(self, audio_files: List[Dict[str, Any]], max_duration: float, save_combined: bool = True) -> AudioFileClip:
        """Create a single combined audio track from all audio files"""
        
        print("🎵 Creating combined audio track...")
        
        # Create a temporary combined audio file
        temp_audio_file = os.path.join(self.temp_dir, "combined_audio.mp3")
        final_audio_file = "combined_audio_final.mp3"  # Save for inspection
        
        try:
            # Load all audio files and combine them
            audio_clips = []
            current_time = 0
            
            for i, audio_info in enumerate(audio_files):
                if current_time >= max_duration:
                    break
                    
                audio_file = audio_info["output_file"]
                if not os.path.exists(audio_file):
                    print(f"⚠️ Audio file not found: {audio_file}")
                    continue
                
                try:
                    # Load audio clip
                    audio_clip = AudioFileClip(audio_file)
                    
                    # Calculate duration for this clip
                    remaining_time = max_duration - current_time
                    clip_duration = min(audio_clip.duration, remaining_time)
                    
                    # Trim if necessary
                    if clip_duration < audio_clip.duration:
                        audio_clip = audio_clip.subclip(0, clip_duration)
                    
                    # Set start time
                    audio_clip = audio_clip.set_start(current_time)
                    audio_clips.append(audio_clip)
                    
                    print(f"✅ Added audio {i+1}: {clip_duration:.2f}s at {current_time:.2f}s")
                    current_time += clip_duration
                    
                except Exception as e:
                    print(f"⚠️ Error loading audio {i+1}: {e}")
                    continue
            
            if not audio_clips:
                raise Exception("No valid audio clips found")
            
            # Combine all audio clips
            print("🔗 Combining audio clips...")
            if len(audio_clips) == 1:
                combined_audio = audio_clips[0]
            else:
                combined_audio = concatenate_audioclips(audio_clips)
            
            # Save combined audio to temporary file
            print(f"💾 Saving combined audio to: {temp_audio_file}")
            combined_audio.write_audiofile(
                temp_audio_file,
                verbose=False,
                logger=None,
                codec='mp3',
                bitrate='192k'
            )
            
            # Also save final combined audio for inspection
            if save_combined:
                print(f"💾 Saving final combined audio to: {final_audio_file}")
                combined_audio.write_audiofile(
                    final_audio_file,
                    verbose=False,
                    logger=None,
                    codec='mp3',
                    bitrate='192k'
                )
                print(f"🔍 You can inspect the combined audio: {final_audio_file}")
            
            # Close individual clips
            for clip in audio_clips:
                clip.close()
            combined_audio.close()
            
            # Load the saved combined audio file
            final_audio = AudioFileClip(temp_audio_file)
            print(f"✅ Combined audio track ready: {final_audio.duration:.2f}s")
            
            return final_audio
            
        except Exception as e:
            print(f"❌ Error creating combined audio: {e}")
            raise e
    
    def create_shorts_video(self, story_segments: List[str], 
                           audio_files: List[Dict[str, Any]],
                           title: str, output_file: str,
                           background_video: Optional[str] = None) -> Dict[str, Any]:
        """Create complete YouTube Shorts video with improved audio handling"""
        
        try:
            print(f"🎬 Starting video creation...")
            print(f"   Segments: {len(story_segments)}")
            print(f"   Audio files: {len(audio_files)}")
            print(f"   Output: {output_file}")
            
            # Check if we have audio files
            if not audio_files:
                print("❌ No audio files provided")
                return {"success": False, "error": "No audio files provided for video creation"}
            
            # Calculate total duration
            total_duration = sum(audio_info["duration"] for audio_info in audio_files)
            max_duration = min(total_duration, 120)  # Limit to 2 minutes
            
            print(f"📊 Total duration: {max_duration:.1f}s")
            
            # Step 1: Create combined audio track FIRST (and save it)
            combined_audio = self.create_combined_audio_track(audio_files, max_duration, save_combined=True)
            actual_duration = combined_audio.duration
            
            # Step 2: Create background video to match audio duration
            print("🎨 Creating background...")
            if background_video and os.path.exists(background_video):
                bg_clip = VideoFileClip(background_video)
                bg_clip = bg_clip.resize(height=self.video_config.height)
                if bg_clip.duration < actual_duration:
                    bg_clip = bg_clip.loop(duration=actual_duration)
                else:
                    bg_clip = bg_clip.subclip(0, actual_duration)
                background = bg_clip
            else:
                background = self.create_background(actual_duration, "gradient")
            
            print("✅ Background created")
            
            # Step 3: Create text overlays
            print("📝 Creating text overlays...")
            text_clips = []
            current_time = 0
            
            for i, (segment, audio_info) in enumerate(zip(story_segments, audio_files)):
                if current_time >= actual_duration:
                    break
                
                # Calculate duration for this text
                remaining_time = actual_duration - current_time
                text_duration = min(audio_info["duration"], remaining_time)
                
                try:
                    text_clip = self.create_text_clip(
                        text=segment,
                        duration=text_duration,
                        start_time=current_time
                    )
                    text_clips.append(text_clip)
                    print(f"   ✅ Text {i+1} added ({text_duration:.2f}s)")
                    
                except Exception as e:
                    print(f"   ⚠️ Error creating text {i+1}: {e}")
                
                current_time += text_duration
            
            # Step 4: Add title overlay
            print("🏷️ Adding title...")
            try:
                title_duration = min(3, actual_duration)
                title_clip = self.create_text_clip(
                    text=title,
                    duration=title_duration,
                    start_time=0,
                    font_size=int(self.video_config.font_size * 1.2)
                )
                title_clip = title_clip.set_position(('center', 50))
                text_clips.append(title_clip)
                print("✅ Title added")
            except Exception as e:
                print(f"⚠️ Error adding title: {e}")
            
            # Step 5: Compose video (background + text overlays)
            print("🎞️ Composing video...")
            all_clips = [background] + text_clips
            
            video_composite = CompositeVideoClip(
                all_clips, 
                size=(self.video_config.width, self.video_config.height)
            ).set_duration(actual_duration)
            
            # Step 6: Add audio to the composed video
            print("🔊 Adding audio to video...")
            final_video = video_composite.set_audio(combined_audio)
            
            # Step 7: Export with specific settings for audio preservation
            print(f"💾 Exporting video ({actual_duration:.2f}s)...")
            
            # Use optimized settings for better audio quality
            final_video.write_videofile(
                output_file,
                fps=24,
                codec='libx264',
                audio_codec='aac',
                audio_bitrate='128k',
                bitrate='5000k',  # Video bitrate
                verbose=False,
                logger=None,
                temp_audiofile=None,  # Let MoviePy handle temp files
                remove_temp=True,
                write_logfile=False
            )
            
            print("✅ Video export completed")
            
            # Step 8: Verify the final video has audio
            print("🔍 Verifying final video...")
            try:
                test_video = VideoFileClip(output_file)
                has_audio = test_video.audio is not None
                final_duration = test_video.duration
                audio_duration = test_video.audio.duration if has_audio else 0
                
                print(f"📊 Final verification:")
                print(f"   Video duration: {final_duration:.2f}s")
                print(f"   Has audio: {has_audio}")
                print(f"   Audio duration: {audio_duration:.2f}s")
                
                test_video.close()
                
                if not has_audio:
                    print("⚠️ WARNING: Final video has no audio track!")
                    
            except Exception as e:
                print(f"⚠️ Could not verify final video: {e}")
                has_audio = None
                audio_duration = 0
            
            # Step 9: Clean up
            print("🧹 Cleaning up...")
            final_video.close()
            combined_audio.close()
            background.close()
            for clip in text_clips:
                clip.close()
            
            # Clean up temporary audio file (but keep the final combined audio)
            temp_audio_file = os.path.join(self.temp_dir, "combined_audio.mp3")
            if os.path.exists(temp_audio_file):
                try:
                    os.remove(temp_audio_file)
                except:
                    pass
            
            return {
                "success": True,
                "output_file": output_file,
                "duration": actual_duration,
                "has_audio": has_audio,
                "audio_duration": audio_duration,
                "segments_used": len(text_clips) - 1,  # Subtract title
                "combined_audio_file": "combined_audio_final.mp3"
            }
            
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            print(f"❌ Video creation error: {e}")
            print(f"Details: {error_details}")
            
            return {
                "success": False,
                "error": str(e),
                "error_details": error_details
            }

    def create_natural_dummy_audio_file(self, filename: str = "test_audio.mp3", duration: float = 5.0, content: str = "test") -> bool:
        """Create more natural-sounding dummy audio file"""
        try:
            print(f"🎵 Creating natural dummy audio file: {filename}")
            
            sample_rate = 44100
            
            # Create different types of audio based on content
            if "family" in content.lower():
                # Gentle tone for family content
                frequencies = [220, 330, 440]  # Harmonious chord
                audio_data = np.zeros(int(sample_rate * duration))
                
                for freq in frequencies:
                    t = np.linspace(0, duration, int(sample_rate * duration), False)
                    wave = np.sin(2 * np.pi * freq * t) * (0.1 / len(frequencies))
                    audio_data += wave
                
            elif "letter" in content.lower() or "change" in content.lower():
                # Rising/falling tones for dramatic content
                t = np.linspace(0, duration, int(sample_rate * duration), False)
                frequency_sweep = 200 + 200 * np.sin(t * 2)  # Sweep from 200 to 400 Hz
                audio_data = np.sin(2 * np.pi * frequency_sweep * t) * 0.15
                
            elif "book" in content.lower() or "hidden" in content.lower():
                # Mysterious low tones
                t = np.linspace(0, duration, int(sample_rate * duration), False)
                audio_data = (np.sin(2 * np.pi * 150 * t) + 
                             0.5 * np.sin(2 * np.pi * 225 * t)) * 0.1
                
            elif "truth" in content.lower() or "shocking" in content.lower():
                # Sharp, attention-grabbing sound
                t = np.linspace(0, duration, int(sample_rate * duration), False)
                audio_data = np.sin(2 * np.pi * 800 * t) * 0.2 * np.exp(-t * 0.5)  # Decaying tone
                
            else:
                # Default pleasant tone
                t = np.linspace(0, duration, int(sample_rate * duration), False)
                audio_data = np.sin(2 * np.pi * 300 * t) * 0.15
            
            # Add gentle fade in/out to prevent clicks
            fade_samples = int(0.1 * sample_rate)  # 0.1 second fade
            
            # Fade in
            for i in range(fade_samples):
                audio_data[i] *= (i / fade_samples)
            
            # Fade out
            for i in range(fade_samples):
                audio_data[-(i+1)] *= (i / fade_samples)
            
            # Reshape to 2D array for AudioArrayClip
            audio_data = audio_data.reshape(-1, 1)
            
            # Create AudioArrayClip
            audio_clip = AudioArrayClip(audio_data, fps=sample_rate)
            
            # Write to file
            audio_clip.write_audiofile(filename, verbose=False, logger=None)
            audio_clip.close()
            
            print(f"✅ Natural dummy audio file created: {filename}")
            return True
            
        except Exception as e:
            print(f"❌ Error creating natural dummy audio: {e}")
            import traceback
            print(f"Traceback: {traceback.format_exc()}")
            return False

# Test the improved video creator
def test_improved_video_creator():
    print("🧪 Testing IMPROVED video creator with natural audio...")
    
    creator = YouTubeShortsCreator()
    
    # Test with dummy data
    test_segments = [
        "I thought I knew my family",
        "But everything changed when I found the letter", 
        "Hidden in my father's old books",
        "The truth was more shocking than I imagined"
    ]
    
    # Create natural-sounding dummy audio files
    audio_files = []
    for i, segment in enumerate(test_segments):
        audio_filename = f"natural_audio_{i+1}.mp3"
        
        if not os.path.exists(audio_filename):
            print(f"⚠️ Creating natural audio file {i+1}/{len(test_segments)}...")
            if creator.create_natural_dummy_audio_file(audio_filename, duration=3.5, content=segment):
                audio_files.append({
                    "output_file": audio_filename,
                    "duration": 3.5,
                    "segment_index": i,
                    "text": segment
                })
            else:
                print(f"❌ Failed to create audio file {i+1}")
                return
        else:
            audio_files.append({
                "output_file": audio_filename,
                "duration": 3.5,
                "segment_index": i,
                "text": segment
            })
    
    print(f"✅ Natural audio files ready: {len(audio_files)} files")
    
    # Create the video
    result = creator.create_shorts_video(
        story_segments=test_segments,
        audio_files=audio_files,
        title="SHOCKING Family Secret Revealed 😱",
        output_file="test_shorts_IMPROVED.mp4"
    )

    if result["success"]:
        print(f"✅ IMPROVED video created successfully!")
        print(f"Output: {result['output_file']}")
        print(f"Duration: {result['duration']:.2f} seconds")
        print(f"Has audio: {result['has_audio']}")
        print(f"Audio duration: {result['audio_duration']:.2f} seconds")
        print(f"Combined audio saved as: {result['combined_audio_file']}")
        
        if result['has_audio']:
            print("🎉 SUCCESS! Video should now have natural-sounding audio!")
            print("🔍 Check these files:")
            print(f"   📹 Video: {result['output_file']}")
            print(f"   🎵 Combined audio: {result['combined_audio_file']}")
        else:
            print("❌ Still no audio detected")
            
    else:
        print(f"❌ Video creation failed: {result['error']}")

if __name__ == "__main__":
    test_improved_video_creator()
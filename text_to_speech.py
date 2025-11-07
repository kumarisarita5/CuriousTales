import os
import azure.cognitiveservices.speech as speechsdk
from typing import List, Dict, Any
import tempfile
from config import config

class TextToSpeechGenerator:
    def __init__(self):
        self.speech_config = self._setup_speech_config()
        self.voice_styles = {
            "dramatic": "en-US-AriaNeural",
            "emotional": "en-US-SaraNeural", 
            "storytelling": "en-US-GuyNeural",
            "intense": "en-US-JasonNeural"
        }
    
    def _setup_speech_config(self):
        """Initialize Azure Speech Service with validation"""
        azure_config = config["azure"]
        
        print(f"🔧 Setting up Azure Speech Service...")
        print(f"   Region: {azure_config.speech_region}")
        print(f"   Key: {azure_config.speech_key[:10]}...{azure_config.speech_key[-10:]}")
        
        # Validate credentials
        if not azure_config.speech_key or not azure_config.speech_region:
            raise ValueError("Azure Speech credentials are missing. Check AZURE_SPEECH_KEY and AZURE_SPEECH_REGION in .env file")
        
        speech_config = speechsdk.SpeechConfig(
            subscription=azure_config.speech_key,
            region=azure_config.speech_region
        )
        
        # High quality audio for video
        speech_config.set_speech_synthesis_output_format(
            speechsdk.SpeechSynthesisOutputFormat.Audio48Khz192KBitRateMonoMp3
        )
        
        print("✅ Azure Speech Service configured")
        return speech_config

    def create_ssml(self, text: str, voice: str = "en-US-AriaNeural", 
                   style: str = "dramatic", rate: str = "medium") -> str:
        """Create SSML for enhanced speech synthesis"""
        
        # Escape XML special characters in text
        text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;").replace("'", "&apos;")
        
        ssml = f"""<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xmlns:mstts="https://www.w3.org/2001/mstts" xml:lang="en-US">
    <voice name="{voice}">
        <mstts:express-as style="{style}" stressLevel="moderate">
            <prosody rate="{rate}" pitch="medium">
                {text}
            </prosody>
        </mstts:express-as>
    </voice>
</speak>"""
        return ssml
    
    def generate_audio(self, text: str, output_file: str, 
                      voice_style: str = "dramatic") -> Dict[str, Any]:
        """Generate audio from text with emotional styling"""
        
        try:
            voice = self.voice_styles.get(voice_style, "en-US-AriaNeural")
            
            print(f"🎤 Generating audio for: '{text[:50]}...'")
            print(f"   Voice: {voice}")
            print(f"   Output: {output_file}")

            # Create SSML for dramatic effect
            ssml_text = self.create_ssml(
                text=text,
                voice=voice,
                style="dramatic" if voice_style in ["dramatic", "intense"] else "friendly",
                rate="medium"
            )
            
            print(f"📝 SSML: {ssml_text[:100]}...")
            
            # Configure audio output
            audio_config = speechsdk.audio.AudioOutputConfig(filename=output_file)
            
            # Create synthesizer
            synthesizer = speechsdk.SpeechSynthesizer(
                speech_config=self.speech_config,
                audio_config=audio_config
            )
            
            print("🔄 Starting speech synthesis...")
            
            # Generate speech
            result = synthesizer.speak_ssml_async(ssml_text).get()
            
            print(f"📊 Synthesis result: {result.reason}")
            
            if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                # Calculate duration more accurately
                if hasattr(result, 'audio_data') and result.audio_data:
                    # For MP3 at 48kHz, estimate duration
                    duration = len(result.audio_data) / (48000 * 0.125)  # Rough estimate for MP3
                else:
                    duration = len(text.split()) * 0.6  # Estimate: ~0.6 seconds per word
                
                print(f"✅ Audio generated successfully: {duration:.1f}s")
                
                return {
                    "success": True,
                    "output_file": output_file,
                    "duration": duration,
                    "audio_data": result.audio_data if hasattr(result, 'audio_data') else None,
                    "voice_used": voice
                }
            else:
                error_details = ""
                if result.reason == speechsdk.ResultReason.Canceled:
                    cancellation = speechsdk.CancellationDetails.from_result(result)
                    error_details = f"Cancellation reason: {cancellation.reason}"
                    if cancellation.reason == speechsdk.CancellationReason.Error:
                        error_details += f", Error code: {cancellation.error_code}, Error details: {cancellation.error_details}"
                
                print(f"❌ Speech synthesis failed: {result.reason}")
                print(f"   Details: {error_details}")
                
                return {
                    "success": False,
                    "error": f"Speech synthesis failed: {result.reason}",
                    "error_details": error_details
                }
                
        except Exception as e:
            print(f"❌ Exception during audio generation: {e}")
            return {
                "success": False,
                "error": f"Exception: {str(e)}"
            }
    
    def test_connection(self) -> bool:
        """Test Azure Speech Service connection"""
        try:
            print("🧪 Testing Azure Speech Service connection...")
            
            # Test with simple text
            test_text = "Hello, this is a test of Azure Speech Service."
            
            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as temp_file:
                result = self.generate_audio(test_text, temp_file.name, "dramatic")
                
                if result["success"]:
                    print("✅ Azure Speech Service test passed!")
                    print(f"   Test file: {temp_file.name}")
                    print(f"   Duration: {result['duration']:.1f}s")
                    
                    # Clean up test file
                    try:
                        os.unlink(temp_file.name)
                    except:
                        pass
                    
                    return True
                else:
                    print(f"❌ Azure Speech Service test failed: {result['error']}")
                    if 'error_details' in result:
                        print(f"   Details: {result['error_details']}")
                    return False
                    
        except Exception as e:
            print(f"❌ Speech service test exception: {e}")
            return False
    
    def generate_segmented_audio(self, segments: List[str], 
                               output_dir: str, voice_style: str = "dramatic") -> List[Dict[str, Any]]:
        """Generate audio for multiple text segments"""
        
        print(f"🎤 Generating audio for {len(segments)} segments...")
        
        # Test connection first
        if not self.test_connection():
            print("❌ Azure Speech Service test failed. Check your credentials and try again.")
            return []
        
        os.makedirs(output_dir, exist_ok=True)
        audio_files = []
        
        for i, segment in enumerate(segments):
            print(f"\n📝 Processing segment {i+1}/{len(segments)}")
            output_file = os.path.join(output_dir, f"segment_{i+1:03d}.mp3")
            
            result = self.generate_audio(
                text=segment,
                output_file=output_file,
                voice_style=voice_style
            )

            if result["success"]:
                result["segment_index"] = i
                result["text"] = segment
                audio_files.append(result)
                print(f"✅ Segment {i+1} completed")
            else:
                print(f"❌ Failed to generate audio for segment {i+1}: {result['error']}")
                
                # Try with simplified approach for failed segments
                print("🔄 Trying simplified approach...")
                simple_result = self._generate_simple_audio(segment, output_file)
                if simple_result["success"]:
                    simple_result["segment_index"] = i
                    simple_result["text"] = segment
                    audio_files.append(simple_result)
                    print(f"✅ Segment {i+1} completed with simple approach")
        
        print(f"\n🎉 Audio generation complete: {len(audio_files)}/{len(segments)} segments successful")
        return audio_files
    
    def _generate_simple_audio(self, text: str, output_file: str) -> Dict[str, Any]:
        """Generate audio with simplified settings (fallback method)"""
        try:
            print("🔄 Using simplified TTS approach...")
            
            # Use simple text instead of SSML
            audio_config = speechsdk.audio.AudioOutputConfig(filename=output_file)
            synthesizer = speechsdk.SpeechSynthesizer(
                speech_config=self.speech_config,
                audio_config=audio_config
            )
            
            # Set voice directly
            self.speech_config.speech_synthesis_voice_name = "en-US-AriaNeural"
            
            # Use simple speak_text instead of SSML
            result = synthesizer.speak_text_async(text).get()
            
            if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                duration = len(text.split()) * 0.6  # Estimate duration
                
                return {
                    "success": True,
                    "output_file": output_file,
                    "duration": duration,
                    "voice_used": "en-US-AriaNeural"
                }
            else:
                return {
                    "success": False,
                    "error": f"Simple synthesis failed: {result.reason}"
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": f"Simple synthesis exception: {str(e)}"
            }

# Test the TTS functionality
def test_tts():
    try:
        tts = TextToSpeechGenerator()
        
        # Test connection first
        if not tts.test_connection():
            print("❌ TTS connection test failed")
            return
        
        test_text = "I never thought my life would change in just one second, but when I opened that door, everything I believed was a lie."

        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as temp_file:
            result = tts.generate_audio(test_text, temp_file.name)

            if result["success"]:
                print(f"✅ TTS Test Success!")
                print(f"Audio file: {result['output_file']}")
                print(f"Duration: {result['duration']:.2f} seconds")
                print(f"Voice: {result['voice_used']}")
            else:
                print(f"❌ TTS Test Failed: {result['error']}")
                
    except Exception as e:
        print(f"❌ TTS Test Exception: {e}")

if __name__ == "__main__":
    test_tts()
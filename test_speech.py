import os
from dotenv import load_dotenv
import azure.cognitiveservices.speech as speechsdk
import tempfile

load_dotenv()

def test_azure_speech():
    """Test Azure Speech Service credentials and connection"""
    
    # Get credentials
    speech_key = os.getenv("AZURE_SPEECH_KEY")
    speech_region = os.getenv("AZURE_SPEECH_REGION")
    
    print("🧪 Testing Azure Speech Service")
    print(f"Region: {speech_region}")
    print(f"Key: {speech_key[:10]}...{speech_key[-10:] if speech_key else 'MISSING'}")
    
    if not speech_key or not speech_region:
        print("❌ Missing Azure Speech credentials!")
        print("Please check AZURE_SPEECH_KEY and AZURE_SPEECH_REGION in your .env file")
        return False
    
    try:
        # Create speech config
        speech_config = speechsdk.SpeechConfig(
            subscription=speech_key,
            region=speech_region
        )
        
        # Test simple synthesis
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
            audio_config = speechsdk.audio.AudioOutputConfig(filename=temp_file.name)
            synthesizer = speechsdk.SpeechSynthesizer(
                speech_config=speech_config, 
                audio_config=audio_config
            )
            
            print("🔄 Testing speech synthesis...")
            result = synthesizer.speak_text_async("Hello, this is a test.").get()
            
            if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                print("✅ SUCCESS! Azure Speech Service is working correctly")
                print(f"Test audio saved to: {temp_file.name}")
                return True
            else:
                print(f"❌ FAILED! Reason: {result.reason}")
                
                if result.reason == speechsdk.ResultReason.Canceled:
                    cancellation = speechsdk.CancellationDetails.from_result(result)
                    print(f"Cancellation reason: {cancellation.reason}")
                    if cancellation.reason == speechsdk.CancellationReason.Error:
                        print(f"Error code: {cancellation.error_code}")
                        print(f"Error details: {cancellation.error_details}")
                
                return False
                
    except Exception as e:
        print(f"❌ EXCEPTION: {e}")
        return False

if __name__ == "__main__":
    test_azure_speech()
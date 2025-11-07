import asyncio
import os
import tempfile
from typing import Dict, Any
from datetime import datetime

class YouTubeShortsBot:
    def __init__(self):
        """Initialize the bot with better error handling"""
        print("🤖 Initializing YouTube Shorts Bot...")
        
        try:
            print("📝 Loading story generator...")
            from story_generator import EmotionalStoryGenerator
            self.story_generator = EmotionalStoryGenerator()
            print("✅ Story generator loaded")

            print("🎤 Loading text-to-speech...")
            from text_to_speech import TextToSpeechGenerator
            self.tts_generator = TextToSpeechGenerator()
            print("✅ Text-to-speech loaded")

            print("🎬 Loading video creator...")
            from video_creator import YouTubeShortsCreator
            self.video_creator = YouTubeShortsCreator()
            print("✅ Video creator loaded")

            # print("📺 Loading YouTube uploader...")
            # from youtube_uploader import YouTubeUploader
            # self.youtube_uploader = YouTubeUploader()
            # print("✅ YouTube uploader loaded")

            self.temp_dir = "temp_output/"
            os.makedirs(self.temp_dir, exist_ok=True)
            
            print("🎉 Bot initialization complete!")
            
        except Exception as e:
            print(f"❌ Bot initialization failed: {e}")
            print("\n🔧 Troubleshooting steps:")
            print("1. Check that client_secrets.json exists and is valid")
            print("2. Verify all environment variables in .env file")
            print("3. Ensure all dependencies are installed")
            raise e
    
    async def create_and_upload_short(self, background_video: str = None) -> Dict[str, Any]:
        """Complete pipeline: Generate story -> Create video -> Upload to YouTube"""
        
        try:
            print("🚀 Starting YouTube Shorts creation pipeline...")

            # Step 1: Generate story
            print("\n📖 Generating emotional story...")
            story_package = await self.story_generator.generate_story()

            print(f"✅ Story generated: {story_package['word_count']} words")
            print(f"🎭 Theme: {story_package['theme']}")
            print(f"📄 Story preview: {story_package['story']}...")

            # Save to a .txt file
            with open(f"story_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt", "w", encoding="utf-8") as file:
                print("\n💾 Saving story to text file...")
                file.write(story_package['story'])
            
            # Step 2: Break story into segments
            print("\n✂️ Breaking story into segments...")
            segments = self.story_generator.get_story_segments(
                story_package['story'], 
                max_segment_length=20  # Shorter segments for better pacing
            )
            print(f"✅ Created {len(segments)} segments for TTS")
            
            # Step 3: Generate audio
            print("\n🎤 Generating text-to-speech...")
            audio_dir = os.path.join(self.temp_dir, f"audio_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
            os.makedirs(audio_dir, exist_ok=True)

            audio_files = self.tts_generator.generate_segmented_audio(
                segments=segments,
                output_dir=audio_dir,
                voice_style="dramatic"
            )

            print(f"✅ Generated {len(audio_files)} audio files")
            total_audio_duration = sum(af["duration"] for af in audio_files)
            print(f"⏱️ Total audio duration: {total_audio_duration:.1f} seconds")
            
            # Step 4: Create video
            print("\n🎬 Creating YouTube Shorts video...")
            video_filename = f"shorts_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp4"
            video_path = os.path.join(self.temp_dir, video_filename)
            
            video_result = self.video_creator.create_shorts_video(
                story_segments=segments,
                audio_files=audio_files,
                title=story_package["titles"][0] if story_package["titles"] else "Shocking Story",
                output_file=video_path,
                background_video=background_video
            )

            if not video_result["success"]:
                return {
                    "success": False,
                    "error": f"Video creation failed: {video_result['error']}"
                }

            print(f"✅ Video created: {video_result['duration']:.1f} seconds")

            # Step 5: Upload to YouTube
            print("\n📺 Uploading to YouTube...")
            upload_result = self.youtube_uploader.upload_video(
                video_file=video_path,
                story_package=story_package
            )

            if upload_result["success"]:
                print(f"🎉 SUCCESS! Video uploaded to YouTube!")
                print(f"🔗 Video URL: {upload_result['video_url']}")

                return {
                    "success": True,
                    "video_url": upload_result["video_url"],
                    "video_id": upload_result["video_id"],
                    "title": upload_result["title"],
                    "story_theme": story_package["theme"],
                    "duration": video_result["duration"],
                    "local_video_path": video_path
                }
            else:
                print(f"❌ Upload failed: {upload_result['error']}")
                return {
                    "success": False,
                    "error": f"Upload failed: {upload_result['error']}",
                    "local_video_path": video_path  # Video still created locally
                }
        
        except Exception as e:
            return {
                "success": False,
                "error": f"Pipeline error: {str(e)}"
            }
    
    async def batch_create_shorts(self, count: int = 5) -> list:
        """Create multiple shorts in batch"""
        results = []

        print(f"🎬 Starting batch creation of {count} YouTube Shorts...")

        for i in range(count):
            print(f"\n{'='*50}")
            print(f"🎯 Creating Short {i+1}/{count}")
            print(f"{'='*50}")

            result = await self.create_and_upload_short()
            results.append(result)

            if result["success"]:
                print(f"🎉 Short {i+1} completed successfully! Video URL: {result['video_url']}")
            else:
                print(f"❌ Short {i+1} failed: {result['error']}")

            # Wait between uploads to avoid rate limits
            if i < count - 1:
                print("⏳ Waiting 30 seconds before next upload...")
                await asyncio.sleep(30)
        
        # Summary
        successful = sum(1 for r in results if r["success"])
        print(f"\n🏁 BATCH COMPLETE: {successful}/{count} shorts created successfully")
        
        return results

# CLI interface
async def main():
    try:
        bot = YouTubeShortsBot()
    except Exception as e:
        print(f"\n❌ Failed to initialize bot: {e}")
        print("\n🔧 Please check your setup and try again")
        return
    
    print("\n🎬 YouTube Shorts Automation Bot")
    print("=" * 40)

    while True:
        print("\n📋 Options:")
        print("1. Create single YouTube Short")
        print("2. Create batch of Shorts (5 videos)")
        print("3. Test individual components")
        print("4. Exit")

        choice = input("\nEnter your choice (1-4): ").strip()

        if choice == "1":
            result = await bot.create_and_upload_short()
            if result["success"]:
                print(f"\n🎉 SUCCESS! Your video is live at: {result['video_url']}")
            else:
                print(f"\n❌ Failed: {result['error']}")

        elif choice == "2":
            results = await bot.batch_create_shorts(5)
            successful_urls = [r["video_url"] for r in results if r["success"]]
            if successful_urls:
                print(f"\n🎉 Created {len(successful_urls)} videos:")
                for i, url in enumerate(successful_urls, 1):
                    print(f"   {i}. {url}")

        elif choice == "3":
            print("\n🧪 Testing components...")
            
            # Test story generation
            print("📖 Testing story generation...")
            try:
                story_package = await bot.story_generator.generate_story()
                print(f"✅ Story: {len(story_package['story'].split())} words, Theme: {story_package['theme']}")
            except Exception as e:
                print(f"❌ Story generation failed: {e}")
            
            # Test TTS (with sample text)
            print("🎤 Testing text-to-speech...")
            try:
                with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
                    result = bot.tts_generator.generate_audio(
                        "This is a test of the text to speech system.",
                        tmp.name
                    )
                    print(f"✅ TTS: {'Success' if result['success'] else 'Failed'}")
            except Exception as e:
                print(f"❌ TTS test failed: {e}")
            
            # Test YouTube auth
            print("📺 Testing YouTube authentication...")
            try:
                channel_info = bot.youtube_uploader.get_channel_info()
                print(f"✅ YouTube: {'Connected' if channel_info['success'] else 'Failed'}")
                if channel_info['success']:
                    print(f"   Channel: {channel_info['channel_name']}")
            except Exception as e:
                print(f"❌ YouTube test failed: {e}")

        elif choice == "4":
            print("👋 Goodbye!")
            break
        
        else:
            print("❌ Invalid choice. Please try again.")

if __name__ == "__main__":
    asyncio.run(main())

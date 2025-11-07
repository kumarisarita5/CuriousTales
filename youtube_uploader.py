import os
import pickle
import json
from typing import Dict, Any, List, Optional
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload
from config import config

class YouTubeUploader:
    def __init__(self):
        self.youtube_config = config["youtube"]
        self.credentials = None
        self.youtube_service = None
        self._authenticate()
    
    def _validate_client_secrets_file(self, file_path: str) -> bool:
        """Validate that client_secrets.json exists and is valid JSON"""
        try:
            if not os.path.exists(file_path):
                print(f"❌ Client secrets file not found: {file_path}")
                print("📝 Please download client_secrets.json from Google Cloud Console")
                return False
            
            # Check if file is empty
            if os.path.getsize(file_path) == 0:
                print(f"❌ Client secrets file is empty: {file_path}")
                return False
            
            # Try to parse JSON
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Validate structure
            if 'installed' not in data and 'web' not in data:
                print("❌ Invalid client_secrets.json format")
                print("Expected 'installed' or 'web' key in JSON")
                return False
            
            # Check required fields
            client_config = data.get('installed') or data.get('web')
            required_fields = ['client_id', 'client_secret']
            
            for field in required_fields:
                if field not in client_config:
                    print(f"❌ Missing required field '{field}' in client_secrets.json")
                    return False
            
            print("✅ Client secrets file validated successfully")
            return True
            
        except json.JSONDecodeError as e:
            print(f"❌ Invalid JSON in client_secrets.json: {e}")
            print("Please ensure the file contains valid JSON")
            return False
        except Exception as e:
            print(f"❌ Error validating client_secrets.json: {e}")
            return False
    
    def _authenticate(self):
        """Handle YouTube API authentication"""
        try:
            # Validate client secrets file first
            if not self._validate_client_secrets_file(self.youtube_config.client_secrets_file):
                raise Exception("Invalid or missing client_secrets.json file")
            
            creds = None
            token_file = "token.pickle"

            # Load existing credentials
            if os.path.exists(token_file):
                try:
                    with open(token_file, 'rb') as token:
                        creds = pickle.load(token)
                    print("✅ Loaded existing credentials")
                except Exception as e:
                    print(f"⚠️ Could not load existing credentials: {e}")
                    print("Will create new credentials...")
            
            # If no valid credentials, get new ones
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    try:
                        print("🔄 Refreshing expired credentials...")
                        creds.refresh(Request())
                        print("✅ Credentials refreshed successfully")
                    except Exception as e:
                        print(f"⚠️ Could not refresh credentials: {e}")
                        creds = None
                
                if not creds:
                    print("🔐 Starting OAuth flow...")
                    print("📌 A browser window will open for authentication")
                    
                    flow = InstalledAppFlow.from_client_secrets_file(
                        self.youtube_config.client_secrets_file,
                        self.youtube_config.scopes
                    )
                    
                    # Try different ports if default fails
                    ports_to_try = [8080, 8081, 8082, 0]  # 0 = random available port
                    
                    for port in ports_to_try:
                        try:
                            creds = flow.run_local_server(port=port)
                            print(f"✅ Authentication successful on port {port}")
                            break
                        except OSError as e:
                            if port == ports_to_try[-1]:  # Last port to try
                                raise e
                            print(f"⚠️ Port {port} not available, trying next...")
                            continue
                
                # Save credentials for next run
                try:
                    with open(token_file, 'wb') as token:
                        pickle.dump(creds, token)
                    print("✅ Credentials saved successfully")
                except Exception as e:
                    print(f"⚠️ Could not save credentials: {e}")
            
            self.credentials = creds
            self.youtube_service = build(
                self.youtube_config.api_service_name,
                self.youtube_config.api_version,
                credentials=creds
            )
            
            print("✅ YouTube service initialized successfully")
            
        except Exception as e:
            print(f"❌ YouTube authentication failed: {e}")
            raise e
    
    def generate_shorts_metadata(self, story_package: Dict[str, Any]) -> Dict[str, Any]:
        """Generate optimized metadata for YouTube Shorts"""
        
        # Select best title (first one generated)
        title = story_package["titles"][0] if story_package["titles"] else "Shocking Personal Story 😱"

        # Generate description
        description = f"""
{story_package["story"][:200]}...

🔥 SHOCKING personal story that will leave you speechless!
💯 Real life experiences that hit different
📖 Based on true events

#Shorts #Story #Shocking #PersonalStory #Viral #MustWatch #Emotional
#TrueStory #{story_package["theme"].replace(" ", "").title()}

Subscribe for more incredible stories! 👍
        """.strip()

        # Generate tags
        tags = [
            "shorts", "story", "personal story", "shocking", "viral",
            "emotional", "true story", "real life", "must watch",
            story_package["theme"], "storytelling", "dramatic"
        ]
        
        return {
            "title": title,
            "description": description,
            "tags": tags,
            "category_id": "24",  # Entertainment category
            "privacy_status": "public"
        }
    
    def upload_video(self, video_file: str, story_package: Dict[str, Any],
                    custom_metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Upload video to YouTube as a Short"""
        
        try:
            # Generate metadata
            if custom_metadata:
                metadata = custom_metadata
            else:
                metadata = self.generate_shorts_metadata(story_package)
            
            # Prepare video upload
            body = {
                "snippet": {
                    "title": metadata["title"],
                    "description": metadata["description"],
                    "tags": metadata["tags"],
                    "categoryId": metadata["category_id"]
                },
                "status": {
                    "privacyStatus": metadata["privacy_status"],
                    "selfDeclaredMadeForKids": False
                }
            }
            
            # Create media upload object
            media = MediaFileUpload(
                video_file,
                chunksize=-1,
                resumable=True,
                mimetype="video/mp4"
            )
            
            # Execute upload
            insert_request = self.youtube_service.videos().insert(
                part=",".join(body.keys()),
                body=body,
                media_body=media
            )
            
            response = self._resumable_upload(insert_request)
            
            if response:
                video_id = response["id"]
                video_url = f"https://www.youtube.com/watch?v={video_id}"

                return {
                    "success": True,
                    "video_id": video_id,
                    "video_url": video_url,
                    "title": metadata["title"],
                    "privacy_status": metadata["privacy_status"]
                }
            else:
                return {
                    "success": False,
                    "error": "Upload failed - no response received"
                }
                
        except HttpError as e:
            return {
                "success": False,
                "error": f"HTTP Error: {e.resp.status} - {e.content.decode()}"
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Upload error: {str(e)}"
            }
    
    def _resumable_upload(self, insert_request):
        """Handle resumable upload with progress tracking"""
        response = None
        error = None
        retry = 0
        
        while response is None:
            try:
                print(f"Uploading video... (attempt {retry + 1})")
                status, response = insert_request.next_chunk()
                
                if status:
                    progress = int(status.progress() * 100)
                    print(f"Upload progress: {progress}%")

            except HttpError as e:
                if e.resp.status in [500, 502, 503, 504]:
                    # Retriable error
                    retry += 1
                    if retry > 3:
                        print(f"Upload failed after {retry} retries")
                        return None
                    print(f"Retriable error {e.resp.status}, retrying...")
                else:
                    raise e
            except Exception as e:
                print(f"Unexpected error during upload: {e}")
                return None

        print("Upload completed successfully!")
        return response
    
    def get_channel_info(self) -> Dict[str, Any]:
        """Get information about the authenticated channel"""
        try:
            response = self.youtube_service.channels().list(
                part="snippet,statistics",
                mine=True
            ).execute()

            if response["items"]:
                channel = response["items"][0]
                return {
                    "success": True,
                    "channel_id": channel["id"],
                    "channel_name": channel["snippet"]["title"],
                    "subscriber_count": channel["statistics"].get("subscriberCount", "Hidden"),
                    "video_count": channel["statistics"].get("videoCount", 0)
                }
            else:
                return {
                    "success": False,
                    "error": "No channel found"
                }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

# Test YouTube authentication
def test_youtube_auth():
    try:
        uploader = YouTubeUploader()
        channel_info = uploader.get_channel_info()

        if channel_info["success"]:
            print("✅ YouTube authentication successful!")
            print(f"Channel: {channel_info['channel_name']}")
            print(f"Videos: {channel_info['video_count']}")
        else:
            print(f"❌ Authentication failed: {channel_info['error']}")
    except Exception as e:
        print(f"❌ YouTube setup error: {e}")
        print("Make sure you have client_secrets.json in the project directory")

if __name__ == "__main__":
    test_youtube_auth()

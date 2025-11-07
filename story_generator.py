import asyncio
import random
from typing import List, Dict, Any
from semantic_kernel import Kernel
from semantic_kernel.connectors.ai.open_ai import AzureChatCompletion
from semantic_kernel.prompt_template import PromptTemplateConfig
from semantic_kernel.functions import KernelArguments
from config import config

class EmotionalStoryGenerator:
    def __init__(self):
        self.kernel = Kernel()
        self._setup_azure_ai()
        self._create_story_functions()
    
    def _setup_azure_ai(self):
        """Initialize Azure OpenAI connection"""
        azure_config = config["azure"]

        chat_service = AzureChatCompletion(
            deployment_name=azure_config.openai_deployment,
            endpoint=azure_config.openai_endpoint,
            api_key=azure_config.openai_api_key,
            api_version="2024-02-01"
        )
        
        self.kernel.add_service(chat_service)
    
    def _create_story_functions(self):
        """Create semantic functions for story generation"""
        
        # Main story generation prompt
        story_prompt = """
        Create an intensely emotional personal story with maximum shock factor that will captivate viewers immediately.

        Theme: {{$theme}}
        Target Length: {{$max_words}} words maximum
        
        Requirements:
        1. Start with a SHOCKING hook in the first sentence
        2. Use first-person perspective (\"I\" statements)
        3. Include vivid, emotional details
        4. Build to a climactic revelation or twist
        5. End with impact that leaves viewers wanting more but story should have a satisfying conclusion
        6. Make it feel authentic and relatable
        7. Ensure it's appropriate for YouTube (no explicit content)
        
        Structure:
        - Hook (10-15 words): Grab attention immediately
        - Setup (30-40 words): Context and characters
        - Conflict (60-80 words): The main drama/tension
        - Resolution/Twist (20-30 words): Shocking conclusion
        
        Write the story now:
        """
        
        story_config = PromptTemplateConfig(
            template=story_prompt,
            name="story_generator",
            description="Generates emotional stories with shock factor"
        )
        
        self.story_function = self.kernel.add_function(
            plugin_name="StoryPlugin",
            function_name="generate_story",
            prompt_template_config=story_config
        )
        
        # Title generation prompt
        title_prompt = """
        Create a compelling YouTube Shorts title for this story:
        
        Story: {{$story}}
        
        Requirements:
        1. Maximum 60 characters
        2. Use emotional trigger words
        3. Create curiosity gap
        4. Include relevant emojis (2-3 max)
        5. Make it clickable but not clickbait
        
        Generate 3 title options:
        """
        
        title_config = PromptTemplateConfig(
            template=title_prompt,
            name="title_generator",
            description="Generates compelling YouTube titles for emotional stories"
        )
        
        self.title_function = self.kernel.add_function(
            plugin_name="StoryPlugin",
            function_name="generate_title",
            prompt_template_config=title_config
        )
    
    async def generate_story(self) -> Dict[str, Any]:
        """Generate a complete story package"""
        story_config = config["story"]

        # Select random emotional theme
        theme = random.choice(story_config.emotional_themes)
        
        # Generate story
        story_args = KernelArguments(
            theme=theme,
            max_words=story_config.max_words
        )
        
        story_result = await self.kernel.invoke(
            self.story_function,
            story_args
        )
        
        story_text = str(story_result)
        
        # Generate titles
        title_args = KernelArguments(story=story_text)
        title_result = await self.kernel.invoke(
            self.title_function,
            title_args
        )
        
        titles = str(title_result).split('\n')
        titles = [t.strip() for t in titles if t.strip()]
        
        return {
            "story": story_text,
            "theme": theme,
            "titles": titles,
            "word_count": len(story_text.split())
        }
    
    def get_story_segments(self, story: str, max_segment_length: int = 25) -> List[str]:
        """Break story into segments for video timing"""
        words = story.split()
        segments = []
        current_segment = []
        
        for word in words:
            current_segment.append(word)
            if len(current_segment) >= max_segment_length:
                segments.append(' '.join(current_segment))
                current_segment = []
        
        if current_segment:
            segments.append(' '.join(current_segment))
        
        return segments

# Example usage and testing
async def test_story_generator():
    generator = EmotionalStoryGenerator()
    story_package = await generator.generate_story()

    print("Generated Story Package:")
    print(f"Theme: {story_package['theme']}")
    print(f"Word Count: {story_package['word_count']}")
    print(f"\nStory:\n{story_package['story']}")
    print(f"\nTitle Options:")
    for i, title in enumerate(story_package['titles'], 1):
        print(f"{i}. {title}")

    segments = generator.get_story_segments(story_package['story'])
    print(f"\nStory Segments ({len(segments)} parts):")
    for i, segment in enumerate(segments, 1):
        print(f"{i}. {segment}")

if __name__ == "__main__":
    asyncio.run(test_story_generator())

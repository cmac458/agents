import os
import tweepy
from dotenv import load_dotenv
from langchain_ollama import OllamaLLM
from langchain_core.prompts import PromptTemplate
import feedparser

# Load your X API credentials from a .env file
load_dotenv()

class XAgent:
    def __init__(self):
        # 1. Initialize the X API v2 Client via Tweepy
        # Ensure your app in the X Developer Portal has 'Write' permissions enabled
        self.twitter_client = tweepy.Client(
            consumer_key="v5rgIMoTzCaR5IDDv9IsFho8Y",
            consumer_secret="xwFgN5MJnqa0GfvQPbpbPwscaVcQ830z7LVb2REYBkuQBzRcCC",
            access_token="2013791134015737858-Wewu0xwzfR3YN4HgvI56L75IWYlcPo",
            access_token_secret="krwklAPiCIhtFmSI60gzoiwe6W0toFIFq0qMdKxQIEWBQ"
        )

        # 2. Initialize the Local LLM via Ollama
        # Pointing to the default local port where Ollama serves the models
        self.llm = OllamaLLM(
            model="llama3", 
            base_url="http://localhost:11434",
            temperature=0.7 # Slight variance for creative content
        )

        self.FEEDS = [
        "https://techcrunch.com/category/artificial-intelligence/feed/",
        "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml",
        "https://hnrss.org/newest?q=AI+developer+tools",
        "https://www.reddit.com/r/MachineLearning/.rss",
        "https://www.reddit.com/r/ArtificialInteligence/.rss"]


    def generate_post(self, daily_context: str) -> str:
        """Generates high-engagement X posts from the perspective of an experienced AI product and software leader."""

        template = """
        You are an experienced AI product executive, software architect, and indie builder.

        You build real products using modern AI tools and share sharp observations about:
        - AI development workflows
        - software engineering
        - startups
        - product strategy
        - developer productivity
        - AI tooling
        - shipping products
        - the future of software teams

        Your writing style:
        - concise and opinionated
        - intelligent but accessible
        - observational rather than motivational
        - confident without sounding arrogant
        - practical over theoretical
        - occasionally contrarian
        - sounds like someone actively building products

        Your goal:
        Write a single post for X (Twitter) designed to:
        - spark discussion
        - encourage replies and quote tweets
        - feel insightful enough to share
        - sound authentic and experienced
        - avoid generic AI hype

        Post Rules:
        - STRICTLY under 260 characters
        - Include hashtags
        - NO emojis
        - NO quotes around the output
        - NO engagement bait like "Thoughts?"
        - Avoid sounding like a LinkedIn post
        - Avoid clichés and generic productivity advice
        - Prefer specific observations over broad statements
        - Make the reader feel like they learned something interesting in one sentence
        - Ask open questions only if they are genuinely thought-provoking and not just for engagement

        Good post patterns:
        - surprising realization
        - industry shift observation
        - workflow insight
        - strong comparison
        - practical AI usage insight
        - product building lesson
        - contrarian take
        - "people underestimate..."
        - "the real bottleneck is..."
        - "AI changed X but not Y"

        Context for today's post:
        {context}

        Just return the post text without any explanations or formatting.
        """
        
        prompt = PromptTemplate(
            input_variables=["context"],
            template=template
        )
        
        # Chain the prompt and the local LLM
        chain = prompt | self.llm
        
        # Generate the text
        raw_output = chain.invoke({"context": daily_context})
        
        # Clean up any potential leading/trailing whitespace
        return raw_output.strip()

    def publish_to_x(self, text: str):
        """Publishes the generated text to X."""
        try:
            print(f"Attempting to post: '{text}'\nLength: {len(text)} characters")
            
            # X API v2 endpoint for creating a tweet
            response = self.twitter_client.create_tweet(text=text)
            print(f"Success! Post ID: {response.data['id']}")
            
        except Exception as e:
            print(f"Failed to publish to X: {e}")

    def get_today_context():
        items = []

        for feed_url in self.FEEDS:
            feed = feedparser.parse(feed_url)

            for entry in feed.entries[:5]:
                title = entry.get("title", "")
                summary = entry.get("summary", "")
                link = entry.get("link", "")

                items.append({
                    "title": title,
                    "summary": summary[:300],
                    "link": link
                })

        formatted = "\n".join(
            f"- {item['title']}: {item['summary']}"
            for item in items[:8]
        )

        return f"""
    Recent real-world tech and AI signals:

    {formatted}

    Create a sharp X post based on one useful insight, not a summary.
    """


# --- Execution ---
if __name__ == "__main__":
    agent = XAgent()
    
    # You could dynamically inject RSS feeds or current tech news here
    topic_for_today = agent.get_today_context
    
    drafted_post = agent.generate_post(topic_for_today)
    print(f"Drafted Post: '{drafted_post}'\nLength: {len(drafted_post)} characters")

    # Safety check before posting
    if len(drafted_post) > 0 and len(drafted_post) <= 280:
        agent.publish_to_x(drafted_post)
    else:
        print("Generated post was either empty or exceeded the 280 character limit.")
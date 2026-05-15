from __future__ import annotations


class XReplyClient:
    def __init__(
        self,
        api_key: str,
        api_secret: str,
        access_token: str,
        access_token_secret: str,
    ) -> None:
        import tweepy

        self.client = tweepy.Client(
            consumer_key=api_key,
            consumer_secret=api_secret,
            access_token=access_token,
            access_token_secret=access_token_secret,
        )

    def reply(self, tweet_id: str, text: str) -> str:
        if not tweet_id:
            raise ValueError("Missing tweet_id.")
        if not text.strip():
            raise ValueError("Reply text is empty.")
        if len(text) > 280:
            raise ValueError("Reply is longer than 280 characters.")

        response = self.client.create_tweet(
            text=text.strip(),
            in_reply_to_tweet_id=tweet_id,
        )
        return response.data["id"]

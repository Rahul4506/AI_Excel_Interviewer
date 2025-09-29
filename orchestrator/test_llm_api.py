# test_groq_api.py
import os
import asyncio
from groq import AsyncGroq
from dotenv import load_dotenv

load_dotenv()

async def main():
    if not os.getenv("GROQ_API_KEY"):
        print("Error: GROQ_API_KEY is not set in your .env file.")
        return

    print("Testing connection to Groq API...")
    client = AsyncGroq()
    
    try:
        chat_completion = await client.chat.completions.create(
            messages=[{"role": "user", "content": "Explain the importance of low latency."}],
            model="gemma2-9b-it",
        )
        response = chat_completion.choices[0].message.content
        print("\n✅ Test successful! Groq responded:")
        print(response)
    except Exception as e:
        print(f"\n❌ Test failed. Error: {e}")

if __name__ == "__main__":
    asyncio.run(main())
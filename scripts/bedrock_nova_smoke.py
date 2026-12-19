import boto3
from dotenv import load_dotenv
import os

load_dotenv()

client = boto3.client("bedrock-runtime", region_name=os.getenv("AWS_REGION"))

response = client.converse(
    modelId=os.getenv("BEDROCK_CHAT_MODEL"),
    messages=[{"role": "user", "content": [{"text": "Explain RAG in one sentence."}]}],
    inferenceConfig={"maxTokens": 200},
)

print("\n========== NOVA LITE RESPONSE ==========\n")

print(response["output"]["message"]["content"][0]["text"])

print("\nNova Lite is working!")

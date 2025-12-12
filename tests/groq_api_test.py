import os
from groq import Groq
from dotenv import load_dotenv
# Load environment variables
load_dotenv()

GROQ_API_KEY = os.getenv('GROQ_API_KEY')
model = os.getenv('LLM_MODEL')

client = Groq(api_key=GROQ_API_KEY,)

completion = client.chat.completions.create(
    model=model,                                # https://console.groq.com/docs/reasoning      -> groq reasoning models docs
    messages=[
        {
            "role": "system",
            "content": "You are a helpful assistant."
        },
        {
            "role": "user",
            "content": "Explain the importance of large language models in short",
        }
    ],
    temperature=1,
    max_completion_tokens=200,
    top_p=1,
    reasoning_effort="medium",
    stream=True,
    stop=None
)
# Response streaming
for chunk in completion:
    print(chunk.choices[0].delta.content or "", end="")




# chat_completion = client.chat.completions.create(
#     messages=[
#         {
#             "role": "system",
#             "content": "You are a helpful assistant."
#         },
#         {
#             "role": "user",
#             "content": "Explain the importance of large language models",
#         }
#     ],
#     model="llama-3.3-70b-versatile",
#     temperature=0.3,
#     max_completion_tokens=200,
#     top_p=1,
#     # stop=None,
#     stream=True,
    
# )
# print(chat_completion.choices[0].message.content)


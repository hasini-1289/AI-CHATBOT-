import os   # reads env variables from .env file
import json  # parses json data
from dotenv import load_dotenv # loads env variables
from groq import Groq # connets to groq api
from fastapi import FastAPI, HTTPException # creates api endpoints
from fastapi.responses import StreamingResponse
from pydantic import BaseModel,Field,field_validator # defines and validates req data 
from typing import Literal

load_dotenv()
api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    raise ValueError("GROQ_API_KEY is missing from your .env file.")
client = Groq(api_key=api_key)


app = FastAPI()
class Message(BaseModel):
    role: Literal["user", "assistant"] # reject invalid roles
    content: str = Field(min_length=1,max_length=4000) # Rejects empty message content
    @field_validator("content") # tells pydantic to validate the content field
    @classmethod
    def validate_content(cls, value):
        if not value.strip(): # strip removes spaces from the beginning and end of the string. If the stripped string is empty, it means the original string contained only spaces.
            raise ValueError("Message cannot contain only spaces.")
    
        return value


class ChatRequest(BaseModel):
    messages: list[Message] = Field(min_length=1, max_length=20)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    

@app.get("/")
def home():
    return {"message": "Lets check AI Chatbot"}

@app.post("/chat")
def chat(request: ChatRequest):
    system_message = {
        "role" : "system",
        "content" : "You are a helpful assistant."
    }
    messages =[system_message]
    for message in request.messages: 
        if message.role not in ("user","assistant"):
             raise HTTPException(
            status_code=400,
            detail="Invalid role. Only user and assistant are allowed."
        )
        messages.append({"role": message.role, "content": message.content})
    try:
        response = client.chat.completions.create(
            model= "openai/gpt-oss-20b",
            messages= messages,
            temperature=request.temperature
        )
        assistant_message = response.choices[0].message.content
        return {"assistant_message": assistant_message}
    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Unable to get a response from the AI service.")
    
@app.post("/chat/stream")
def chat_stream(request: ChatRequest):
        system_message = {
            "role": "system",
            "content": "You are a helpful assistant."
        }
        messages = [system_message]
        for message in request.messages:
            if message.role not in ("user", "assistant"):
                raise HTTPException(
                    status_code=400,
                    detail="Invalid role. Only user and assistant are allowed."
                )
            messages.append({
                "role": message.role,
                "content": message.content
            })

        def generate_response():

            try:
                stream = client.chat.completions.create(
                    model="openai/gpt-oss-20b",
                    messages=messages,
                    temperature=request.temperature,
                    stream=True
                )

                for chunk in stream:

                    content = chunk.choices[0].delta.content

                    if content:
                        event_data = json.dumps({
                            "content": content
                        })

                        yield f"data: {event_data}\n\n"

                yield f"data: {json.dumps({'done': True})}\n\n"

            except Exception:
                error_data = json.dumps({
                    "error": "Unable to generate AI response."
                })

                yield f"data: {error_data}\n\n"

        return StreamingResponse(
            generate_response(),
            media_type="text/event-stream"
        )

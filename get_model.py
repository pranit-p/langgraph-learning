from langchain_groq import ChatGroq
import os
 


token = os.getenv('token')
model = ChatGroq(model="llama-3.1-8b-instant",api_key=token)

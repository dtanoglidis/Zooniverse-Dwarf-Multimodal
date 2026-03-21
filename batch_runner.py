import config
import pandas as pd
from openai import OpenAI
import json 
import sys

openai_api_key = config.OPENAI_KEY
client = OpenAI(api_key=openai_api_key)


import re
from google import genai
import os
import json
from dotenv import load_dotenv

def analyze_text_with_gemini(text, city):

    """
    Sends the text to Gemini with instructions to:
    - Act as intelligent medical analysis system
    - Diagnose disease
    - Assign severity (low, medium, high)
    - Suggest seeing a doctor
    - Return JSON with 'diagnosis' and 'severity' and 'recommendation
    """

    load_dotenv()
    system_prompt = (
        "You are a medical AI assistant. "
        "Analyze the following medical report. location of patient is {city}. "
        "Return a JSON object with two keys: "
        "'diagnosis' (name of disease/condition) and "
        "'severity' (low, medium, high). "
        "'recommendation' (suggest seeing which category of specialist)."
        "Keep the JSON valid, do not include extra text."
    )

    full_prompt = f"{system_prompt}\n\nReport Text:\n{text}"
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    response = client.models.generate_content(
    model="gemini-2.5-flash", contents=full_prompt
    )

    ai_output = response.candidates[0].content.parts[0].text
    print("Raw AI output:", ai_output)

    try:
        return extract_diagnosis_from_response(str(ai_output))
    except json.JSONDecodeError:
        analysis = {"diagnosis": "Not found", "severity": "Unknown", "recommendation": "none"}

    return analysis
def extract_diagnosis_from_response(response_text):
    try:
        cleaned_text = response_text.strip()
        
        # Remove ```json and ``` markers
        cleaned_text = re.sub(r'^```json\s*', '', cleaned_text)
        cleaned_text = re.sub(r'\s*```$', '', cleaned_text)
        cleaned_text = cleaned_text.strip()
        
        print(f"Debug - Cleaned text: {cleaned_text}")
        
        start = cleaned_text.find("{")
        end = cleaned_text.rfind("}") 
        if start != -1 and end != -1:
           cleaned_text[start: end + 1]
           data = json.loads(cleaned_text)     
           print(f"Debug - Parsed JSON: {data}")   
           return data
    except Exception as e:
        print("JSON parse error:", e)
        return {
            "diagnosis": "Unknown",
            "severity": "Unknown",
            "recommendation": "Consult physician"
        }
from django.shortcuts import render
from django.core.files.storage import FileSystemStorage
from django.http import JsonResponse
from datetime import datetime
import hashlib
import os
import requests
import json

# --- 1. Hugging Face X-Ray API ---
def analyze_xray_hf(image_path):
    # Yeh ek public, pre-trained pneumonia detection model hai
    API_URL = "https://api-inference.huggingface.co/models/nickmuchi/vit-finetuned-chest-xray-pneumonia"
    headers = {"Authorization": f"Bearer {os.getenv('HF_API_TOKEN')}"}
    
    try:
        with open(image_path, "rb") as f:
            image_data = f.read()
            
        print("Sending X-Ray to Hugging Face...")
        response = requests.post(API_URL, headers=headers, data=image_data)
        
        if response.status_code == 200:
            result = response.json()
            # Result usually list of dicts hoti hai: [{'label': 'PNEUMONIA', 'score': 0.98}, ...]
            top_prediction = result[0]
            label = top_prediction['label'].upper()
            confidence = round(top_prediction['score'] * 100, 2)
            return label, confidence
        else:
            return "ERROR_INFERENCE", 0
    except Exception as e:
        print(f"HF API Error: {e}")
        return "ERROR_INFERENCE", 0

# --- 2. Groq Llama-3 API (Replaces Local Ollama) ---
def generate_clinical_report(symptoms, cnn_result, language="English"):
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {os.getenv('GROQ_API_KEY')}",
        "Content-Type": "application/json"
    }
    
    prompt = f"""
    Act as an expert emergency medical triage assistant. Analyze both to generate a synthesis report for the attending doctor.

    ### Patient Symptoms Text:
    {symptoms}

    ### Automated Chest X-Ray Finding (via CNN):
    {cnn_result}

    ### Output Requirements:
    1. Overall Triage Priority (Use one: RED - Immediate/High, YELLOW - Urgent/Moderate, GREEN - Standard/Low)
    2. Summary of Findings (Provide concise reasoning combining symptoms and X-ray)
    3. Recommended Next Steps (Specific clinical actions or prioritizations for the physician)
    
    CRITICAL INSTRUCTION: Write the ENTIRE report strictly in the {language} language. Do not use asterisks (*) for bolding.
    """
    
    payload = {
        "model": "llama3-8b-8192", # Llama 3 8B model hosted on Groq
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3
    }
    
    try:
        print("Sending data to Groq Llama-3...")
        response = requests.post(url, headers=headers, json=payload)
        if response.status_code == 200:
            data = response.json()
            # Clean text by removing asterisks if any
            clean_text = data['choices'][0]['message']['content'].replace("*", "")
            return clean_text
        else:
            return "Error: Failed to generate report from Groq AI."
    except Exception as e:
        print(f"Groq API Error: {e}")
        return "Error: Unable to connect to Groq."


# --- MAIN VIEWS ---
def home(request):
    return render(request, 'triage/index.html')

def triage_form(request):
    if request.method == 'POST':
        symptoms = request.POST.get('symptoms')
        selected_language = request.POST.get('language', 'English')
        xray_image = request.FILES.get('xray_image')
        
        if xray_image:
            fs = FileSystemStorage()
            filename = fs.save(xray_image.name, xray_image)
            image_path = fs.path(filename)
            image_url = fs.url(filename)
            
            # 1. Image ko X-Ray API par bhejo
            cnn_label, confidence = analyze_xray_hf(image_path)
            cnn_result_text = f"{cnn_label} detected with {confidence}% confidence."
            
            # 2. Result aur symptoms ko Llama-3 API par bhejo
            ai_report = generate_clinical_report(symptoms, cnn_result_text, selected_language)
            
            # Blockchain-style hash & timestamp (jo tere frontend me already set tha)
            report_content = f"{symptoms}|{cnn_label}|{ai_report}"
            report_hash = hashlib.sha256(report_content.encode('utf-8')).hexdigest()
            generation_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")
            
            # 3. Final JSON Response wapas frontend ko bhej do
            return JsonResponse({
                'status': 'completed',
                'image_url': image_url,
                'data': {
                    'cnn_result': cnn_label,
                    'confidence': confidence,
                    'ai_synthesis': ai_report,
                    'report_hash': report_hash,
                    'generation_time': generation_time
                }
            })
            
    return render(request, 'triage/triage_form.html')
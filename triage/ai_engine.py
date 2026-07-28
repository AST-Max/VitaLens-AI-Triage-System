import torch
import torchvision.transforms as transforms
from PIL import Image
import requests
import json
import os

# --- Configuration ---
PATH_TO_PTH_MODEL = 'path/to/your/model.pth' # <--- Apna actual PyTorch model path yahan daalna

# --- 1. PyTorch CNN X-Ray Inference ---
def predict_xray(image_path):
    """
    Loads saved X-ray image, runs standard pre-processing, 
    and passes it through the PyTorch CNN model to predict Pneumonia.
    """
    transform = transforms.Compose([
        transforms.Resize((224, 224)),  
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])
    
    image = Image.open(image_path).convert('RGB')
    input_tensor = transform(image).unsqueeze(0) 
    
    if os.path.exists(PATH_TO_PTH_MODEL):
        try:
            model = torch.load(PATH_TO_PTH_MODEL, map_location=torch.device('cpu')) 
            model.eval() 
            
            with torch.no_grad():
                output = model(input_tensor)
                probabilities = torch.nn.functional.softmax(output[0], dim=0)
                
            prediction_index = torch.argmax(probabilities).item()
            confidence = probabilities[prediction_index].item() * 100
            
            class_labels = ["NORMAL", "PNEUMONIA DETECTED"]
            prediction_label = class_labels[prediction_index]
            
        except Exception as e:
            print(f"Error during PyTorch inference: {e}")
            prediction_label, confidence = "ERROR_INFERENCE", 0
    else:
        print(f"PyTorch model not found at '{PATH_TO_PTH_MODEL}'. Using simulation data.")
        prediction_label = "PNEUMONIA DETECTED" 
        confidence = 97.5 
    
    return prediction_label, confidence


# --- 2. Ollama Local LLM Clinical Synthesis ---
# NAYA CHANGE: selected_language ko function argument mein add kiya (default 'English' rakha hai)
def analyze_symptoms_and_xray(symptoms, cnn_result, selected_language="English"):
    """
    Calls the local Ollama server to generate a triage report.
    """
    url = "http://localhost:11434/api/generate"
    
    # PROMPT KO THEEK KIYA: Ek single, clean f-string banaya hai
    prompt = f"""
    Act as an expert emergency medical triage assistant. I will provide symptoms text and a 
    Chest X-Ray automated finding. Analyze both to generate a synthesis report for the attending doctor.

    ### Patient Symptoms Text:
    {symptoms}

    ### Automated Chest X-Ray Finding (via CNN):
    {cnn_result}

    ### Output Requirements (Generate exactly these sections):
    1. Overall Triage Priority (Use one: RED - Immediate/High, YELLOW - Urgent/Moderate, GREEN - Standard/Low)
    2. Summary of Findings (Provide concise reasoning combining symptoms and X-ray)
    3. Recommended Next Steps (Specific clinical actions or prioritizations for the physician)
    
    Keep the report professional, direct, and focused on risk prioritization.

    CRITICAL INSTRUCTION: You MUST write the ENTIRE report strictly in the {selected_language} language. 
    Do not use English unless the selected language is English.
    """
    
    payload = {
        "model": "llama3",  # Ensure this matches the model you downloaded via Ollama
        "prompt": prompt,
        "stream": False     # Keep false to get the full response at once
    }
    
    try:
        # Requesting Ollama Local API
        # Increased timeout to 300 seconds (5 minutes) for heavy local processing
        response = requests.post(url, json=payload, timeout=300)        
        if response.status_code == 200:
            data = response.json()
            # Asterisks (**) ko hata kar clean text return karega
            clean_text = data.get("response", "Error: Empty response...").replace("**", "")
            return clean_text
        else:
            print(f"Ollama Error Status: {response.status_code}")
            return "Error: Failed to generate report from local AI."
            
    except requests.exceptions.ConnectionError:
        print("CRITICAL: Cannot connect to Ollama. Is the Ollama app running in the background?")
        return "Error: Local AI server (Ollama) is offline. Please start it."
    except Exception as e:
        print(f"Error during Ollama API call: {e}")
        return "Error: Unable to generate AI analysis. Consult physician immediately."
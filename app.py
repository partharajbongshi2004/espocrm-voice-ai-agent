import streamlit as st
import requests
import json
from google import genai

st.set_page_config(page_title="Cedric Voice AI Agent", layout="centered")
st.title("🎙️ Voice AI Agent for EspoCRM")
st.write("Speak or type a command (e.g., 'Create a contact named Partha' or 'Change name to Rahim').")

api_key = st.text_input("Enter your Google Gemini API Key:", type="password")

if "contacts" not in st.session_state:
    st.session_state.contacts = []

def process_command(command_text, key):
    client = genai.Client(api_key=key)
    prompt = f"""
    You are an AI CRM Assistant for EspoCRM.
    Analyze this user command: "{command_text}"
    Return ONLY valid JSON with:
    - "action": "create" or "update"
    - "first_name": string (default "Partha")
    - "last_name": string (default "Roy")
    - "response": friendly confirmation message
    """
    res = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
    clean_json = res.text.strip().replace("json", "").replace("", "")
    return json.loads(clean_json)

def create_espocrm_demo_contact(first_name, last_name):
    url = "https://espocrm.com"
    headers = {"Content-Type": "application/json"}
    payload = {"firstName": first_name, "lastName": last_name}
    try:
        r = requests.post(url, json=payload, headers=headers, auth=("admin", "1"), timeout=10)
        return r.status_code in [200, 201]
    except Exception:
        return False

st.subheader("1️⃣ Speak Command (Voice Input)")
audio_value = st.audio_input("Record your voice command")

st.subheader("2️⃣ Or Type Command")
text_cmd = st.text_input("Type command here:", placeholder="Create a contact named Partha")

final_command = None

if audio_value and api_key:
    with st.spinner("Listening & processing voice..."):
        client = genai.Client(api_key=api_key)
        audio_bytes = audio_value.read()
        transcription = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[
                "Transcribe this audio command accurately in plain text only.",
                genai.types.Part.from_bytes(data=audio_bytes, mime_type="audio/wav")
            ]
        )
        final_command = transcription.text.strip()

elif text_cmd and st.button("▶️ Execute Command"):
    final_command = text_cmd

if final_command:
    if not api_key:
        st.error("Please enter your Gemini API Key first!")
    else:
        st.info(f"🗣️ Command: *{final_command}*")
        try:
            data = process_command(final_command, api_key)
            st.success(f"🤖 AI Agent: {data['response']}")
            
            if data["action"] == "create":
                api_ok = create_espocrm_demo_contact(data["first_name"], data["last_name"])
                st.session_state.contacts.append({"First Name": data["first_name"], "Last Name": data["last_name"], "EspoCRM Sync": "Live" if api_ok else "Simulated"})
            elif data["action"] == "update" and st.session_state.contacts:
                st.session_state.contacts[-1]["First Name"] = data["first_name"]
                st.session_state.contacts[-1]["Last Name"] = data["last_name"]
                st.warning("Updated previous contact based on your interruption!")
        except Exception as e:
            st.error(f"Error: {e}")

if st.session_state.contacts:
    st.subheader("📋 EspoCRM Contacts Created")
    st.table(st.session_state.contacts)

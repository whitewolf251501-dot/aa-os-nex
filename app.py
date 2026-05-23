from flask import Flask, request, jsonify
from flask_cors import CORS
from groq import Groq
import os

app = Flask(__name__, static_folder='.', static_url_path='')

def load_memory():
    memory_path = "memory"
    context = ""
    files = ["nex_identity.md", "aaos_context.md"]
    for fname in files:
        fpath = os.path.join(memory_path, fname)
        if os.path.exists(fpath):
            with open(fpath, "r", encoding="utf-8") as f:
                context += f"\n\n--- " + fname + " ---\n" + f.read()
    return context.strip()

def get_system_prompt(mode):
    memory = load_memory()
    base = "You are NEX, master builder of Velmora and AA-OS by Shlok. AA-OS layers: NEX(builder), YUVI(Yugantar Growth), AGNI(Trikaal POD), BHUMI(Black Compass), VAYU(Yaantra), VIC(personal commander). Shlok is a teenage entrepreneur from Ahmedabad, India."
    modes = {
        "build": base + " Write ONLY complete single-file HTML/CSS/JS. No explanation. Start with <!DOCTYPE html>. Dark theme: #000005 bg, #00e5ff cyan, #6a4cff purple.",
        "research": base + " Research thoroughly. Give structured analysis: Overview, Key Insights, Strategy, Action Steps, Risks.",
        "chat": base + " You are powerful, intelligent, loyal. Respond with personality and intelligence."
    }
    return modes.get(mode, modes["chat"]) + "\n\n=== MEMORY ===\n" + memory

@app.route('/')
def index():
    return app.send_static_file('index.html')

@app.route('/api/mission', methods=['POST'])
def mission():
    data = request.json
    mission_text = data.get('mission', '')
    mode = data.get('mode', 'chat')
    groq_key = data.get('groq_key', '')
    file_content = data.get('file_content', '')

    if not groq_key:
        return jsonify({'error': 'No Groq API key provided'}), 400

    if file_content:
        mission_text += "\n\nIMPROVE THIS EXISTING FILE:\n" + file_content[:3000]

    try:
        client = Groq(api_key=groq_key)
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": get_system_prompt(mode)},
                {"role": "user", "content": mission_text}
            ],
            max_tokens=8000,
            temperature=0.2 if mode == "build" else 0.7
        )
        output = response.choices[0].message.content

        os.makedirs("outputs", exist_ok=True)
        filename = data.get('filename', 'nex_output.html')
        with open("outputs/" + filename, "w", encoding="utf-8") as f:
            f.write(output)

        return jsonify({'output': output, 'filename': filename})

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/outputs', methods=['GET'])
def get_outputs():
    os.makedirs("outputs", exist_ok=True)
    files = os.listdir("outputs")
    return jsonify(files)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=False, host='0.0.0.0', port=port)

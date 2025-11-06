from flask import Flask, request, jsonify
from supabase import create_client, Client
from dotenv import load_dotenv
from flask_cors import CORS
import os
import re


load_dotenv()
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")


if not SUPABASE_URL or not SUPABASE_KEY:
    raise RuntimeError("Missing SUPABASE_URL or SUPABASE_KEY in environment")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

app = Flask(__name__)
CORS(app, origins=["*"])

# Regex-based text splitter
def split_text(text: str):
    pattern = r'(\W+)'
    tokens = re.split(pattern, text)
    return [t for t in tokens if t != '']

# Query known words for a user from Supabase
def query_known_words_for_user(words: list):
    response = supabase.table('known_words') \
        .select('german') \
        .in_('german', words) \
        .execute()

    # if response.error:
    #     print("Error fetching known words:", response.error)
    #     return set()
    return set(item['german'] for item in response.data)

# Query all known words for a user from Supabase
def query_all_known_words_for_user():
    response = supabase.table('known_words') \
        .select('german', 'english') \
        .execute()

    # if response.error:
    #     print("Error fetching known words:", response.error)
    #     return set()
    return response.data

# Query german/english translations from Supabase
def query_translations(words: list):
    response = supabase.table('all_german_words') \
        .select('german, english') \
        .in_('german', words) \
        .execute()

    # if response.error:
    #     print("Error fetching translations:", response.error)
    #     return []

    return response.data

# Merge tokens into final list with english translations
def build_word_translation_list(words_to_check, known_words, translated_words):
    translation_dict = {item['german']: item['english']
                        for item in translated_words}

    result = []
    for word in words_to_check:
        if re.match(r'\w+', word):
            if word in known_words:
                english = ""
            else:
                english = translation_dict.get(word, "")
        else:
            english = ""
        result.append({"german": word, "english": english})
        # if word in known_words:
        #     english = ""
        # else:
        #     english = translation_dict.get(word, "")
        # result.append({"german": word, "english": english})
    return result

@app.route('/getWords', methods=['GET'])
def get_all_known_words():
    known_words = query_all_known_words_for_user()
    return jsonify(known_words)


@app.route('/translateText', methods=['POST'])
def translate_text():
    data = request.get_json()
    text = data.get('text', '')
    # user_id = data.get('user_id', '') 
    words_only = split_text(text)

    # words_only = [t for t in tokens if re.match(r'\w+', t)]
    # print()
    known_words = query_known_words_for_user(words_only)
    translated_words = query_translations(words_only)

    result = build_word_translation_list(
        words_only, known_words, translated_words)
    return jsonify(result)


@app.route('/', methods=['GET'])
def home():
    return 'Hello, Flask is running!'

if __name__ == '__main__':
    app.run(debug=False)
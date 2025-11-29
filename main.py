import os
import discord
import google.generativeai as genai
from dotenv import load_dotenv

# --- main.py の一番上に追加 ---
from server import keep_alive

# .envファイルから環境変数を読み込む
load_dotenv()
TOKEN = os.getenv('DISCORD_TOKEN')
API_KEY = os.getenv('GEMINI_API_KEY')

# Geminiの設定
genai.configure(api_key=API_KEY)

# ★性格設定（ここを変えるとキャラが変わります）
SYSTEM_PROMPT = "あなたは親切なAIアシスタントです。"

model = genai.GenerativeModel(
    'gemini-2.5-flash',
    system_instruction=SYSTEM_PROMPT
)

# Discordの設定
intents = discord.Intents.default()
intents.message_content = True 
client = discord.Client(intents=intents)

# ★会話の履歴を保存する辞書（メモリ）
# キー：チャンネルID、値：Geminiのチャットセッション
chat_sessions = {}

@client.event
async def on_ready():
    print(f'{client.user} としてログインしました！(会話記憶モード)')

@client.event
async def on_message(message):
    if message.author == client.user:
        return
    if not message.content:
        return

    # ★リセット機能：会話がおかしくなったら「!reset」で記憶消去
    if message.content == "!reset":
        if message.channel.id in chat_sessions:
            del chat_sessions[message.channel.id]
            await message.channel.send("🧹 会話の記憶をリセットしました！")
        else:
            await message.channel.send("記憶はまだありません。")
        return

    async with message.channel.typing():
        try:
            # ★そのチャンネル用のチャットセッションがまだなければ作る
            channel_id = message.channel.id
            if channel_id not in chat_sessions:
                chat_sessions[channel_id] = model.start_chat(history=[])
            
            # 既存のセッションを取り出す
            chat_session = chat_sessions[channel_id]

            # ★履歴付きでメッセージを送信 (send_message_asyncを使用)
            response = await chat_session.send_message_async(message.content)
            
            reply_text = response.text

            # 2000文字制限の処理
            if len(reply_text) > 2000:
                reply_text = reply_text[:1990] + "...(長すぎるため省略)"
            
            await message.channel.send(reply_text)

        except Exception as e:
            print(f"エラーが発生しました: {e}")
            # エラーが出た場合、セッションがおかしくなっている可能性があるので削除しておく
            if message.channel.id in chat_sessions:
                del chat_sessions[message.channel.id]
            await message.channel.send("申し訳ありません。エラーが発生しました（記憶をリセットしました）。")

# --- main.py の一番下 (client.runの前) に追加 ---
keep_alive()
client.run(TOKEN)
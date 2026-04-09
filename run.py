import os
import sys
import webbrowser
import threading
import time
from waitress import serve

# --- このスクリプトがある場所をPythonの検索パスに強制的に追加 ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

# --- サーバーの準備ができた後にブラウザを開くための関数 ---
def open_browser():
    """ サーバーが起動するのを少し待ってからブラウザを開く """
    time.sleep(1.5) # サーバーが準備できるまで1.5秒待つ
    webbrowser.open("http://127.0.0.1:8000/teacher/")

# --- メインの処理 ---
if __name__ == '__main__':
    # wsgiアプリケーションをインポート
    from prog_server.wsgi import application
    
    # サーバー起動のメッセージを表示
    print("======================================================")
    print("  教師用サーバーを起動します...")
    print("======================================================")
    print("\nサーバー待機中...")
    print("準備ができたら、自動的にブラウザで教師用ページを開きます。")
    
    # ブラウザを開く処理を、サーバーの起動を邪魔しないように別スレッドで実行
    browser_thread = threading.Thread(target=open_browser)
    browser_thread.daemon = True
    browser_thread.start()
    
    # サーバーを起動
    serve(application, host='0.0.0.0', port='8000')
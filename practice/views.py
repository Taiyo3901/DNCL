from django.shortcuts import render
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
import json, io, sys, traceback, re, os, csv, zipfile, socket # ★★★ socketを追加 ★★★
from contextlib import redirect_stdout
from collections import defaultdict

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER_CSV_PATH = os.path.join(BASE_DIR, 'users.csv')
CSV_HEADER = ['username', 'password', 'label']

# --- CSV Helper Functions ---
def get_all_users():
    if not os.path.exists(USER_CSV_PATH):
        with open(USER_CSV_PATH, 'w', newline='', encoding='utf-8-sig') as f: writer = csv.DictWriter(f, fieldnames=CSV_HEADER); writer.writeheader()
        return []
    try:
        with open(USER_CSV_PATH, 'r', newline='', encoding='utf-8-sig') as f:
            content = f.read().strip();
            if not content: return []
            f.seek(0); reader = csv.DictReader(f)
            return [{'username': r.get('username'), 'password': r.get('password'), 'label': r.get('label') or '未分類'} for r in reader if r.get('username') and r.get('password') is not None]
    except (IOError, csv.Error): return []

def write_all_users(users_list):
    try:
        with open(USER_CSV_PATH, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=CSV_HEADER); writer.writeheader(); writer.writerows(users_list)
    except IOError: pass

# --- In-memory Data Store ---
classroom_data = {"problem": "ここに問題文が表示されます。", "teacher_code": "", "students": {}}

# ★★★ ここからが修正点 (1/2) ★★★
# --- ローカルIPアドレスを取得するための関数 ---
def get_ip_address():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip_address = s.getsockname()[0]
        s.close()
        return ip_address
    except Exception: return "127.0.0.1"
# ★★★ ここまでが修正点 (1/2) ★★★

# --- Page Rendering Views ---
def index(request): return render(request, 'practice/index.html')

def student_page(request, username):
    if username not in classroom_data["students"]: classroom_data["students"][username] = ""
    return render(request, 'practice/student.html', {'username': username})

# ★★★ ここからが修正点 (2/2) ★★★
def teacher_page(request):
    # IPアドレスを取得
    ip_addr = get_ip_address()
    # テンプレートに渡すデータ（コンテキスト）を作成
    context = {'ip_address': ip_addr}
    # コンテキストをテンプレートに渡してページを描画
    return render(request, 'practice/teacher.html', context)
# ★★★ ここまでが修正点 (2/2) ★★★

def register_page(request):
    users_by_label = defaultdict(list)
    for user in get_all_users(): users_by_label[user['label']].append(user)
    return render(request, 'practice/register.html', {'users_by_label': dict(sorted(users_by_label.items()))})

# (これ以降のAPI Views部分は変更ありません)
# ... (add_user, delete_users, get_updatesなどの関数はそのまま) ...
@csrf_exempt
def student_login(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            username, password = data.get('username'), data.get('password')
            user_found = next((u for u in get_all_users() if u.get('username') == username and u.get('password') == password), None)
            if user_found: return JsonResponse({'status': 'ok', 'redirect_url': f'/student/{username}/'})
            return JsonResponse({'status': 'error', 'message': 'ユーザー名またはパスワードが違います。'})
        except json.JSONDecodeError: return JsonResponse({'status': 'error', 'message': '無効なリクエストです。'}, status=400)
    return JsonResponse({'status': 'error'}, status=400)

@csrf_exempt
def add_user(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            username, password, label = data.get('username'), data.get('password'), data.get('label') or '未分類'
            if not (username and password): return JsonResponse({'status': 'error', 'message': 'ユーザー名とパスワードは必須です。'}, status=400)
            all_users = get_all_users()
            if any(u.get('username') == username for u in all_users): return JsonResponse({'status': 'error', 'message': 'そのユーザー名は既に使用されています。'})
            all_users.append({'username': username, 'password': password, 'label': label})
            write_all_users(all_users)
            return JsonResponse({'status': 'ok'})
        except json.JSONDecodeError: return JsonResponse({'status': 'error', 'message': '無効なリクエストです。'}, status=400)
    return JsonResponse({'status': 'error'}, status=400)

@csrf_exempt
def delete_users(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            label, username = data.get('label'), data.get('username')
            all_users = get_all_users()
            if label:
                users_to_delete = {u['username'] for u in all_users if u.get('label') == label}
                remaining_users = [u for u in all_users if u.get('label') != label]
            elif username:
                users_to_delete = {username}
                remaining_users = [u for u in all_users if u.get('username') != username]
            else: return JsonResponse({'status': 'error'}, status=400)
            for u in users_to_delete:
                if u in classroom_data['students']: del classroom_data['students'][u]
            write_all_users(remaining_users)
            return JsonResponse({'status': 'ok'})
        except json.JSONDecodeError: return JsonResponse({'status': 'error', 'message': '無効なリクエストです。'}, status=400)
    return JsonResponse({'status': 'error'}, status=400)

def get_updates(request):
    all_users_map = {user['username']: user for user in get_all_users()}
    students_with_labels = {
        un: {'code': c, 'label': all_users_map.get(un, {}).get('label', '未分類')}
        for un, c in classroom_data['students'].items()
    }
    return JsonResponse({"problem": classroom_data['problem'], "teacher_code": classroom_data['teacher_code'], "students": students_with_labels})

@csrf_exempt
def update_data(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            data_type = data.get("type")
            if data_type == "submit":
                user, code = data.get('user'), data.get('code')
                if user == "teacher": classroom_data["teacher_code"] = code
                elif user: classroom_data["students"][user] = code
            elif data_type == "problem": classroom_data["problem"] = data.get("content", "")
            return JsonResponse({'status': 'ok'})
        except json.JSONDecodeError: return JsonResponse({'status': 'error', 'message': '無効なリクエストです。'}, status=400)
    return JsonResponse({'status': 'error'}, status=400)

def transpile_dncl_to_python(mixed_code):
    lines = []
    for line in mixed_code.splitlines():
        stripped = line.strip()
        if stripped.startswith('//'): lines.append(re.sub(r'//(.*)', r'#\1', line)); continue
        if stripped.startswith('●'): lines.append(re.sub(r'●\s*([A-Za-z_][A-Za-z0-9_]*)\s*←\s*(.*)', r'\1 = \2', line)); continue
        if stripped.startswith('表示する'): lines.append(re.sub(r'表示する\((.*)\)', r'print(\1)', line)); continue
        if stripped.startswith('もし'): lines.append(re.sub(r'もし\s*(.*?)\s*ならば', r'if \1:', line)); continue
        if stripped.startswith('そうでなければ'): lines.append(re.sub(r'そうでなければ', r'else:', line)); continue
        match = re.match(r'\s*([A-Za-z_][A-Za-z0-9_]*)\s*を\s*(\S+)\s*から\s*(\S+)\s*まで繰り返す', stripped)
        if match:
            var, start, end = match.groups(); indent = line[:line.find(stripped[0])]
            try: lines.append(f'{indent}for {var} in range(int({start}), int({end}) + 1):')
            except ValueError: lines.append(f'{indent}# [変換エラー] {start}または{end}が整数ではありません。')
            continue
        lines.append(line)
    return "\n".join(lines)

@csrf_exempt
def execute_code(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            code = data.get('code', '')
            executable_code = transpile_dncl_to_python(code)
            stdout_capture = io.StringIO()
            with redirect_stdout(stdout_capture): exec(executable_code, {})
            return JsonResponse({'output': stdout_capture.getvalue(), 'error': ''})
        except Exception: return JsonResponse({'output': '', 'error': traceback.format_exc()})
    return JsonResponse({'error': '無効なリクエストです'}, status=400)

def export_student_code(request, username):
    code = classroom_data['students'].get(username, '# この生徒の提出コードはありませんでした。')
    response = HttpResponse(code, content_type='text/plain; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="{username}.py"'
    return response

def export_label_code(request):
    label = request.GET.get('label')
    if not label: return HttpResponse("ラベルが指定されていません。", status=400)
    target_users = {u['username'] for u in get_all_users() if u.get('label') == label}
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
        for username in target_users:
            code = classroom_data['students'].get(username, '# 提出コードがありません。')
            zf.writestr(f"{username}.py", code.encode('utf-8'))
    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/zip')
    response['Content-Disposition'] = f'attachment; filename="{label}_submissions.zip"'
    return response
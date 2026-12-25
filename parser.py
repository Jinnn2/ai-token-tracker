import os
import glob
import sqlite3
import datetime
import urllib.parse
import json
import re
import sys
import time

# Ensure UTF-8 output
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

# Verified Official API Pricing Catalog (USD per 1,000,000 Tokens)
OFFICIAL_VERIFIED_PRICING = {
  # Google Gemini Models (Source: ai.google.dev/pricing)
  'gemini-4-argon': { 'input': 4.00, 'cached': 0.20, 'output': 20.00 },
  'gemini-4-carbon': { 'input': 4.00, 'cached': 0.20, 'output': 20.00 },
  'gemini-4-hydrogen': { 'input': 1.50, 'cached': 0.075, 'output': 7.50 },
  'gemini-4-neon': { 'input': 3.00, 'cached': 0.15, 'output': 15.00 },
  'gemini-helium': { 'input': 1.50, 'cached': 0.075, 'output': 7.50 },
  'gemini-3.8-flash': { 'input': 0.75, 'cached': 0.075, 'output': 3.75 },
  'gemini-3.7-flash': { 'input': 0.75, 'cached': 0.075, 'output': 3.75 },
  'gemini-3.6-flash': { 'input': 0.75, 'cached': 0.075, 'output': 3.75 },
  'gemini-flash': { 'input': 0.10, 'cached': 0.025, 'output': 0.40 },
  'gemini-pro': { 'input': 1.25, 'cached': 0.3125, 'output': 5.00 },
  'gemini-2.5-pro': { 'input': 1.25, 'cached': 0.125, 'output': 10.00 },
  'gemini-2.5-flash': { 'input': 0.30, 'cached': 0.03, 'output': 2.50 },
  
  # Anthropic Claude Models (Source: anthropic.com/pricing)
  'claude-fable-5-2': { 'input': 8.00, 'cached': 0.20, 'output': 40.00 },
  'claude-fable-5-1': { 'input': 10.00, 'cached': 0.25, 'output': 50.00 },
  'claude-fable-5': { 'input': 10.00, 'cached': 1.00, 'output': 50.00 },
  'claude-opus-5-6': { 'input': 4.00, 'cached': 0.20, 'output': 20.00 },
  'claude-opus-5-5': { 'input': 4.00, 'cached': 0.20, 'output': 20.00 },
  'claude-opus-5.5': { 'input': 4.00, 'cached': 0.20, 'output': 20.00 },
  'opus-5.5': { 'input': 4.00, 'cached': 0.20, 'output': 20.00 },
  'claude-sonnet-5-5': { 'input': 2.00, 'cached': 0.10, 'output': 10.00 },
  'claude-sonnet-5.5': { 'input': 2.00, 'cached': 0.10, 'output': 10.00 },
  'sonnet-5.5': { 'input': 2.00, 'cached': 0.10, 'output': 10.00 },
  'claude-haiku-5-5': { 'input': 0.10, 'cached': 0.01, 'output': 0.50 },
  'claude-sonnet': { 'input': 3.00, 'cached': 0.30, 'output': 15.00 },
  'claude-opus': { 'input': 5.00, 'cached': 0.50, 'output': 25.00 },
  'claude-haiku': { 'input': 1.00, 'cached': 0.10, 'output': 5.00 },

  # OpenAI Official API Pricing (Source: openai.com/api/pricing)
  'gpt-6.3-astra': { 'input': 8.00, 'cached': 0.40, 'output': 40.00 },
  'gpt-6.2-sol': { 'input': 2.00, 'cached': 0.10, 'output': 10.00 },
  'gpt-6.2-astra': { 'input': 8.00, 'cached': 0.40, 'output': 40.00 },
  'gpt-6.1-sol': { 'input': 2.00, 'cached': 0.10, 'output': 10.00 },
  'gpt-6.1-terra': { 'input': 1.00, 'cached': 0.05, 'output': 5.00 },
  '6.1sol': { 'input': 2.00, 'cached': 0.10, 'output': 10.00 },
  '6.1-sol': { 'input': 2.00, 'cached': 0.10, 'output': 10.00 },
  'gpt-6.1': { 'input': 2.00, 'cached': 0.10, 'output': 10.00 },
  'gpt-6-astra': { 'input': 10.00, 'cached': 1.00, 'output': 50.00 },
  'gpt-6-luna': { 'input': 0.10, 'cached': 0.01, 'output': 0.50 },
  'gpt-5.6-sol': { 'input': 5.00, 'cached': 0.50, 'output': 40.00 },
  'gpt-5.6-terra': { 'input': 2.00, 'cached': 0.20, 'output': 12.00 },
  'gpt-5.6-luna': { 'input': 0.20, 'cached': 0.02, 'output': 1.20 },
  'gpt-5.6': { 'input': 5.00, 'cached': 0.50, 'output': 40.00 },
  'gpt-5.5': { 'input': 5.00, 'cached': 0.50, 'output': 30.00 },
  'gpt-5-codex': { 'input': 1.25, 'cached': 0.125, 'output': 10.00 },
  'gpt-5.1-codex': { 'input': 1.25, 'cached': 0.125, 'output': 10.00 },
  'gpt-5.3-codex': { 'input': 1.75, 'cached': 0.175, 'output': 14.00 },
  'gpt-5-mini': { 'input': 0.25, 'cached': 0.025, 'output': 2.00 },
  'o3': { 'input': 2.00, 'cached': 0.50, 'output': 8.00 },
  'o3-mini': { 'input': 1.10, 'cached': 0.275, 'output': 4.40 },
  'o4-mini': { 'input': 1.10, 'cached': 0.275, 'output': 4.40 },
  'o1': { 'input': 15.00, 'cached': 7.50, 'output': 60.00 },
  'gpt-4.1': { 'input': 2.00, 'cached': 0.50, 'output': 8.00 },
  'gpt-4.1-mini': { 'input': 0.40, 'cached': 0.10, 'output': 1.60 },
  
  # Default Fallback
  'default': { 'input': 1.00, 'cached': 0.10, 'output': 4.00 }
}

def load_cc_model_pricing():
    """Load exact dynamic pricing catalog from CC-Switch database if present"""
    db_path = os.path.expanduser(r"~\.cc-switch\cc-switch.db")
    pricing_map = {}
    if not os.path.exists(db_path):
        return pricing_map
    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        cursor = conn.cursor()
        cursor.execute("SELECT model_id, input_cost_per_million, cache_read_cost_per_million, output_cost_per_million FROM model_pricing")
        for row in cursor.fetchall():
            mid, inp, cache, out = row
            try:
                pricing_map[mid.strip().lower()] = {
                    'input': float(inp),
                    'cached': float(cache),
                    'output': float(out)
                }
            except Exception:
                pass
        conn.close()
    except Exception:
        pass
    return pricing_map

# Preload CC-Switch pricing catalog
DYNAMIC_CC_PRICING = load_cc_model_pricing()

def get_model_price_rates(model_name):
    m = (model_name or '').strip().lower()
    
    # 1. Exact match against Dynamic CC-Switch pricing catalog (freshest local source)
    if m in DYNAMIC_CC_PRICING:
        return DYNAMIC_CC_PRICING[m]

    # 2. Exact match against Verified Official Pricing
    if m in OFFICIAL_VERIFIED_PRICING:
        return OFFICIAL_VERIFIED_PRICING[m]
        
    # 3. Key prefix/fuzzy match against Verified Official Pricing
    if 'gpt-6.3' in m and 'astra' in m:
        return OFFICIAL_VERIFIED_PRICING['gpt-6.3-astra']
    elif 'gpt-6.2' in m and 'astra' in m:
        return OFFICIAL_VERIFIED_PRICING['gpt-6.2-astra']
    elif 'gpt-6.2' in m and 'sol' in m:
        return OFFICIAL_VERIFIED_PRICING['gpt-6.2-sol']
    elif ('6.1' in m and 'terra' in m):
        return OFFICIAL_VERIFIED_PRICING['gpt-6.1-terra']
    elif ('6.1' in m and 'sol' in m) or m == '6.1sol' or m == '6.1-sol':
        return OFFICIAL_VERIFIED_PRICING['gpt-6.1-sol']
    elif 'gpt-6.1' in m or m.startswith('gpt-6.1') or m.startswith('6.1'):
        return OFFICIAL_VERIFIED_PRICING['gpt-6.1-sol']
    elif 'gpt-6' in m and 'astra' in m:
        return OFFICIAL_VERIFIED_PRICING['gpt-6-astra']
    elif 'gpt-6' in m and 'luna' in m:
        return OFFICIAL_VERIFIED_PRICING['gpt-6-luna']
    elif 'gpt-6' in m or m.startswith('gpt-6'):
        return OFFICIAL_VERIFIED_PRICING['gpt-6.1-sol']
    elif 'gpt-5.6' in m and 'sol' in m:
        return OFFICIAL_VERIFIED_PRICING['gpt-5.6-sol']
    elif 'gpt-5.6' in m and 'luna' in m:
        return OFFICIAL_VERIFIED_PRICING['gpt-5.6-luna']
    elif 'gpt-5.6' in m and 'terra' in m:
        return OFFICIAL_VERIFIED_PRICING['gpt-5.6-terra']
    elif 'gpt-5.6' in m or m.startswith('gpt-5.6'):
        return OFFICIAL_VERIFIED_PRICING['gpt-5.6-sol']
    elif 'gpt-5.3' in m:
        return OFFICIAL_VERIFIED_PRICING['gpt-5.3-codex']
    elif 'gpt-5.1' in m:
        return OFFICIAL_VERIFIED_PRICING['gpt-5.1-codex']
    elif 'gpt-5' in m and 'mini' in m:
        return OFFICIAL_VERIFIED_PRICING['gpt-5-mini']
    elif 'gpt-5' in m:
        return OFFICIAL_VERIFIED_PRICING['gpt-5-codex']
    elif 'gemini' in m and 'argon' in m:
        return OFFICIAL_VERIFIED_PRICING['gemini-4-argon']
    elif 'gemini' in m and 'carbon' in m:
        return OFFICIAL_VERIFIED_PRICING['gemini-4-carbon']
    elif 'gemini' in m and 'hydrogen' in m:
        return OFFICIAL_VERIFIED_PRICING['gemini-4-hydrogen']
    elif 'gemini' in m and 'neon' in m:
        return OFFICIAL_VERIFIED_PRICING['gemini-4-neon']
    elif 'gemini' in m and 'helium' in m:
        return OFFICIAL_VERIFIED_PRICING['gemini-helium']
    elif 'gemini' in m and '3.8' in m:
        return OFFICIAL_VERIFIED_PRICING['gemini-3.8-flash']
    elif 'gemini' in m and '3.7' in m:
        return OFFICIAL_VERIFIED_PRICING['gemini-3.7-flash']
    elif 'gemini' in m and '3.6' in m:
        return OFFICIAL_VERIFIED_PRICING['gemini-3.6-flash']
    elif 'gemini' in m and 'pro' in m:
        return OFFICIAL_VERIFIED_PRICING['gemini-pro']
    elif 'gemini' in m:
        return OFFICIAL_VERIFIED_PRICING['gemini-3.7-flash']
    elif ('fable' in m or 'mythos' in m) and ('5.2' in m or '5-2' in m or '5_2' in m):
        return OFFICIAL_VERIFIED_PRICING['claude-fable-5-2']
    elif ('fable' in m or 'mythos' in m) and ('5.1' in m or '5-1' in m or '5_1' in m):
        return OFFICIAL_VERIFIED_PRICING['claude-fable-5-1']
    elif 'fable' in m or 'mythos' in m:
        return OFFICIAL_VERIFIED_PRICING['claude-fable-5']
    elif 'opus' in m and ('5.6' in m or '5-6' in m or '5_6' in m):
        return OFFICIAL_VERIFIED_PRICING['claude-opus-5-6']
    elif 'opus' in m and ('5.5' in m or '5-5' in m or '5_5' in m):
        return OFFICIAL_VERIFIED_PRICING['claude-opus-5-5']
    elif 'sonnet' in m and ('5.5' in m or '5-5' in m or '5_5' in m):
        return OFFICIAL_VERIFIED_PRICING['claude-sonnet-5-5']
    elif 'haiku' in m and ('5.5' in m or '5-5' in m or '5_5' in m):
        return OFFICIAL_VERIFIED_PRICING['claude-haiku-5-5']
    elif 'claude' in m and 'haiku' in m:
        return OFFICIAL_VERIFIED_PRICING['claude-haiku']
    elif 'claude' in m and 'opus' in m:
        return OFFICIAL_VERIFIED_PRICING['claude-opus']
    elif 'claude' in m:
        return OFFICIAL_VERIFIED_PRICING['claude-sonnet']
    elif 'o3' in m and 'mini' in m:
        return OFFICIAL_VERIFIED_PRICING['o3-mini']
    elif 'o3' in m:
        return OFFICIAL_VERIFIED_PRICING['o3']
    elif 'o4' in m:
        return OFFICIAL_VERIFIED_PRICING['o4-mini']
    elif 'o1' in m:
        return OFFICIAL_VERIFIED_PRICING['o1']
    elif 'gpt-4.1' in m:
        return OFFICIAL_VERIFIED_PRICING['gpt-4.1']
        
    return OFFICIAL_VERIFIED_PRICING['default']

def calc_cost(input_tokens, cached_tokens, output_tokens, model_name, usd_to_cny=7.25):
    rates = get_model_price_rates(model_name)
    input_cost = (input_tokens / 1000000.0) * rates['input']
    cached_cost = (cached_tokens / 1000000.0) * rates['cached']
    output_cost = (output_tokens / 1000000.0) * rates['output']
    total_cost = input_cost + cached_cost + output_cost
    total_cost_cny = total_cost * usd_to_cny
    
    no_cache_cost = (((input_tokens + cached_tokens) / 1000000.0) * rates['input']) + output_cost
    savings = max(0.0, no_cache_cost - total_cost)
    savings_cny = savings * usd_to_cny

    return {
        'rates': rates,
        'input_cost_usd': round(input_cost, 4),
        'cached_cost_usd': round(cached_cost, 4),
        'output_cost_usd': round(output_cost, 4),
        'total_cost_usd': round(total_cost, 4),
        'total_cost_cny': round(total_cost_cny, 2),
        'savings_usd': round(savings, 4),
        'savings_cny': round(savings_cny, 2)
    }

# ----------------- Protobuf Decoder for Antigravity -----------------
def decode_varint(data, offset):
    res = 0
    shift = 0
    while offset < len(data):
        b = data[offset]
        offset += 1
        res |= (b & 0x7f) << shift
        if not (b & 0x80):
            break
        shift += 7
    return res, offset

def parse_proto(data):
    offset = 0
    fields = {}
    while offset < len(data):
        try:
            tag, offset = decode_varint(data, offset)
        except Exception:
            break
        field_num = tag >> 3
        wire_type = tag & 0x07
        
        if wire_type == 0:
            val, offset = decode_varint(data, offset)
            fields.setdefault(field_num, []).append(('varint', val))
        elif wire_type == 2:
            length, offset = decode_varint(data, offset)
            val_bytes = data[offset:offset+length]
            offset += length
            nested = parse_proto(val_bytes)
            if nested:
                fields.setdefault(field_num, []).append(('nested', nested))
            else:
                try:
                    s = val_bytes.decode('utf-8')
                    fields.setdefault(field_num, []).append(('string', s))
                except Exception:
                    fields.setdefault(field_num, []).append(('bytes', val_bytes))
        elif wire_type == 1:
            val_bytes = data[offset:offset+8]
            offset += 8
            fields.setdefault(field_num, []).append(('64bit', val_bytes))
        elif wire_type == 5:
            val_bytes = data[offset:offset+4]
            offset += 4
            fields.setdefault(field_num, []).append(('32bit', val_bytes))
        else:
            break
    return fields

def get_antigravity_dir():
    return os.path.expanduser(r"~\.gemini\antigravity")

def get_conversation_metadata(conv_id, base_dir):
    meta = {'title': f"会话 ({conv_id[:8]}...)", 'workspace': '默认工作区', 'repo': ''}
    jsonl_path = os.path.join(base_dir, "brain", conv_id, ".system_generated", "logs", "transcript.jsonl")
    if os.path.exists(jsonl_path):
        try:
            with open(jsonl_path, 'r', encoding='utf-8', errors='ignore') as f:
                for line in f:
                    try:
                        d = json.loads(line.strip())
                        if d.get('type') == 'USER_INPUT' and 'content' in d:
                            content = d['content'].strip()
                            if content and not content.startswith('{') and len(content) > 0:
                                meta['title'] = content.split('\n')[0][:80]
                                break
                    except Exception:
                        pass
        except Exception:
            pass

    db_path = os.path.join(base_dir, "conversations", f"{conv_id}.db")
    if os.path.exists(db_path):
        try:
            conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
            cur = conn.cursor()
            cur.execute("SELECT trajectory_metadata_blob FROM conversation_metadata LIMIT 1")
            row = cur.fetchone()
            if row and row[0]:
                blob = row[0]
                p = parse_proto(blob)
                for f_num, vals in p.items():
                    for v_type, val in vals:
                        if v_type == 'string' and ('http' in val or 'git' in val):
                            meta['repo'] = val
                        elif v_type == 'string' and 'file:///' in val:
                            ws_path = val.replace('file:///', '')
                            ws_path = urllib.parse.unquote(ws_path)
                            ws_path = ws_path.replace('/', '\\')
                            meta['workspace'] = ws_path
            conn.close()
        except Exception:
            pass
    return meta

def normalize_antigravity_model(f19, f21):
    if f21 and str(f21).strip():
        return str(f21).strip()
    f19_clean = str(f19 or '').strip()
    if f19_clean:
        return f19_clean
    return 'unknown'

def safe_int(v):
    if isinstance(v, int): return v
    if isinstance(v, float): return int(v)
    if isinstance(v, str) and v.isdigit(): return int(v)
    return 0

# ----------------- Persistent Disk Cache -----------------
DISK_CACHE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "disk_cache.json")
_CACHE_DIRTY = False

_AG_CONV_CACHE = {} # (db_path, mtime, size, usd_to_cny) -> (conv_obj, conv_requests)
_CODEX_JSONL_CACHE = {} # (fp, mtime, size, usd_to_cny) -> res
_CLAUDE_JSONL_CACHE = {} # fp -> {'mtime', 'size', 'res'} (raw token rows, cost computed at aggregation)

def load_disk_cache():
    global _AG_CONV_CACHE, _CODEX_JSONL_CACHE, _CLAUDE_JSONL_CACHE
    if os.path.exists(DISK_CACHE_PATH):
        try:
            with open(DISK_CACHE_PATH, 'r', encoding='utf-8') as f:
                d = json.load(f)
                for path, item in d.get('ag_cache', {}).items():
                    key = (path, item['mtime'], item['size'], 7.25)
                    _AG_CONV_CACHE[key] = (item['obj'], item['reqs'])
                for path, item in d.get('jsonl_cache', {}).items():
                    key = (path, item['mtime'], item['size'], 7.25)
                    _CODEX_JSONL_CACHE[key] = item['res']
                _CLAUDE_JSONL_CACHE.update(d.get('claude_cache', {}))
        except Exception:
            pass

def save_disk_cache():
    global _CACHE_DIRTY
    if not _CACHE_DIRTY:
        return
    try:
        save_obj = {
            'ag_cache': {k[0]: {'mtime': k[1], 'size': k[2], 'obj': v[0], 'reqs': v[1]} for k, v in _AG_CONV_CACHE.items()},
            'jsonl_cache': {k[0]: {'mtime': k[1], 'size': k[2], 'res': v} for k, v in _CODEX_JSONL_CACHE.items()},
            'claude_cache': _CLAUDE_JSONL_CACHE
        }
        with open(DISK_CACHE_PATH, 'w', encoding='utf-8') as f:
            json.dump(save_obj, f, ensure_ascii=False)
        _CACHE_DIRTY = False
    except Exception:
        pass

# Initialize disk cache immediately
load_disk_cache()

# ----------------- Antigravity Token Extractor -----------------

def parse_antigravity_data(usd_to_cny=7.25):
    global _AG_CONV_CACHE, _CACHE_DIRTY
    base_dir = get_antigravity_dir()
    db_pattern = os.path.join(base_dir, "conversations", "*.db")
    db_files = glob.glob(db_pattern)
    
    total_requests = 0
    total_input = 0
    total_cached = 0
    total_output = 0
    total_thoughts = 0
    
    models_summary = {}
    daily_summary = {}
    conversations = []
    
    for db_path in db_files:
        try:
            mtime = os.path.getmtime(db_path)
            size = os.path.getsize(db_path)
        except OSError:
            continue
            
        cache_key = (db_path, mtime, size, usd_to_cny)
        
        if cache_key in _AG_CONV_CACHE:
            conv_obj, conv_requests = _AG_CONV_CACHE[cache_key]
            needs_recalc = any(
                req.get('pricing_rates') != get_model_price_rates(req.get('model'))
                for req in conv_requests
            )
            if needs_recalc:
                conv_cost_usd = 0.0
                conv_savings_usd = 0.0
                for req in conv_requests:
                    calc = calc_cost(req.get('input_tokens', 0), req.get('cached_tokens', 0), req.get('output_tokens', 0), req.get('model'), usd_to_cny)
                    req['total_cost_usd'] = calc['total_cost_usd']
                    req['total_cost_cny'] = calc['total_cost_cny']
                    req['input_cost_usd'] = calc['input_cost_usd']
                    req['cached_cost_usd'] = calc['cached_cost_usd']
                    req['output_cost_usd'] = calc['output_cost_usd']
                    req['savings_usd'] = calc['savings_usd']
                    req['savings_cny'] = calc['savings_cny']
                    req['pricing_rates'] = calc['rates']
                    conv_cost_usd += calc['total_cost_usd']
                    conv_savings_usd += calc['savings_usd']
                conv_obj['total_cost_usd'] = round(conv_cost_usd, 4)
                conv_obj['total_cost_cny'] = round(conv_cost_usd * usd_to_cny, 2)
                conv_obj['savings_usd'] = round(conv_savings_usd, 4)
                conv_obj['savings_cny'] = round(conv_savings_usd * usd_to_cny, 2)
                _CACHE_DIRTY = True
        else:
            conv_id = os.path.splitext(os.path.basename(db_path))[0]
            try:
                conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
                cursor = conn.cursor()
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                tables = [t[0] for t in cursor.fetchall()]
                
                gen_map = {}
                if 'gen_metadata' in tables:
                    cursor.execute("SELECT idx, data FROM gen_metadata")
                    for g_idx, g_data in cursor.fetchall():
                        if g_data:
                            gen_map[g_idx] = g_data
                            
                steps_rows = []
                if 'steps' in tables:
                    cursor.execute("SELECT idx, metadata FROM steps ORDER BY idx ASC")
                    steps_rows = cursor.fetchall()
                    
                conn.close()
            except Exception:
                continue
                
            if not steps_rows and not gen_map:
                continue
                
            meta = get_conversation_metadata(conv_id, base_dir)
            conv_requests = []
            conv_models = set()
            conv_input = 0
            conv_cached = 0
            conv_output = 0
            conv_thoughts = 0
            conv_cost_usd = 0.0
            
            processed_indices = set()
            
            # 1. Process from steps table
            for s_idx, s_meta in steps_rows:
                if not s_meta: continue
                p_meta = parse_proto(s_meta)
                
                ts = None
                if 1 in p_meta and isinstance(p_meta[1][0][1], dict):
                    ts = p_meta[1][0][1].get(1, [(None, None)])[0][1]
                elif 32 in p_meta and isinstance(p_meta[32][0][1], dict):
                    ts = p_meta[32][0][1].get(1, [(None, None)])[0][1]
                    
                dt_str = "N/A"
                if ts:
                    try:
                        dt = datetime.datetime.fromtimestamp(ts)
                        dt_str = dt.strftime('%Y-%m-%d %H:%M:%S')
                    except Exception:
                        pass
                else:
                    dt = datetime.datetime.fromtimestamp(mtime)
                    dt_str = dt.strftime('%Y-%m-%d %H:%M:%S')
                        
                token_info_step = None
                if 9 in p_meta:
                    for _, f9 in p_meta[9]:
                        if isinstance(f9, dict):
                            token_info_step = f9
                            break
                            
                g_data = gen_map.get(s_idx)
                model_name = "Gemini 3.7 Flash (High)"
                
                gen_token_usage = None
                if g_data:
                    p_gen = parse_proto(g_data)
                    for _, f1 in p_gen.get(1, []):
                        if isinstance(f1, dict):
                            f19 = f1.get(19, [(None, None)])[0][1]
                            f21 = f1.get(21, [(None, None)])[0][1]
                            if f19 or f21:
                                model_name = normalize_antigravity_model(f19, f21)
                            if 4 in f1:
                                for _, f4 in f1[4]:
                                    if isinstance(f4, dict):
                                        gen_token_usage = f4
                                        break
                                        
                inp = 0
                cache = 0
                out = 0
                thoughts = 0
                
                if token_info_step:
                    inp = safe_int(token_info_step.get(2, [(None, 0)])[0][1])
                    cache = safe_int(token_info_step.get(5, [(None, 0)])[0][1])
                    out = safe_int(token_info_step.get(3, [(None, 0)])[0][1])
                    thoughts = safe_int(token_info_step.get(10, [(None, 0)])[0][1]) or safe_int(token_info_step.get(9, [(None, 0)])[0][1])
                elif gen_token_usage:
                    inp = safe_int(gen_token_usage.get(2, [(None, 0)])[0][1])
                    cache = safe_int(gen_token_usage.get(5, [(None, 0)])[0][1])
                    out = safe_int(gen_token_usage.get(3, [(None, 0)])[0][1])
                    thoughts = safe_int(gen_token_usage.get(10, [(None, 0)])[0][1]) or safe_int(gen_token_usage.get(9, [(None, 0)])[0][1])
                    
                if inp > 0 or cache > 0 or out > 0:
                    processed_indices.add(s_idx)
                    conv_models.add(model_name)
                    calc = calc_cost(inp, cache, out, model_name, usd_to_cny)
                    conv_requests.append({
                        'idx': len(conv_requests) + 1,
                        'datetime': dt_str,
                        'model': model_name,
                        'input_tokens': inp,
                        'cached_tokens': cache,
                        'thoughts_tokens': thoughts,
                        'output_tokens': out,
                        'total_tokens': inp + cache + out,
                        'total_cost_usd': calc['total_cost_usd'],
                        'total_cost_cny': calc['total_cost_cny'],
                        'input_cost_usd': calc['input_cost_usd'],
                        'cached_cost_usd': calc['cached_cost_usd'],
                        'output_cost_usd': calc['output_cost_usd'],
                        'savings_usd': calc['savings_usd'],
                        'savings_cny': calc['savings_cny'],
                        'pricing_rates': calc['rates'],
                        'platform': 'antigravity'
                    })
                    
                    conv_cost_usd += calc['total_cost_usd']
                    conv_input += inp
                    conv_cached += cache
                    conv_output += out
                    conv_thoughts += thoughts
                    
            # 2. Process any remaining entries from gen_map
            for g_idx, g_data in gen_map.items():
                if g_idx in processed_indices: continue
                p_gen = parse_proto(g_data)
                for _, f1 in p_gen.get(1, []):
                    if not isinstance(f1, dict): continue
                    f19 = f1.get(19, [(None, "unknown")])[0][1]
                    f21 = f1.get(21, [(None, None)])[0][1]
                    model_name = normalize_antigravity_model(f19, f21)
                    
                    gen_token_usage = None
                    if 4 in f1:
                        for _, f4 in f1[4]:
                            if isinstance(f4, dict):
                                gen_token_usage = f4
                                break
                    if gen_token_usage:
                        inp = safe_int(gen_token_usage.get(2, [(None, 0)])[0][1])
                        cache = safe_int(gen_token_usage.get(5, [(None, 0)])[0][1])
                        out = safe_int(gen_token_usage.get(3, [(None, 0)])[0][1])
                        thoughts = safe_int(gen_token_usage.get(10, [(None, 0)])[0][1]) or safe_int(gen_token_usage.get(9, [(None, 0)])[0][1])
                        if inp > 0 or cache > 0 or out > 0:
                            conv_models.add(model_name)
                            calc = calc_cost(inp, cache, out, model_name, usd_to_cny)
                            conv_requests.append({
                                'idx': len(conv_requests) + 1,
                                'datetime': datetime.datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M:%S'),
                                'model': model_name,
                                'input_tokens': inp,
                                'cached_tokens': cache,
                                'thoughts_tokens': thoughts,
                                'output_tokens': out,
                                'total_tokens': inp + cache + out,
                                'total_cost_usd': calc['total_cost_usd'],
                                'total_cost_cny': calc['total_cost_cny'],
                                'input_cost_usd': calc['input_cost_usd'],
                                'cached_cost_usd': calc['cached_cost_usd'],
                                'output_cost_usd': calc['output_cost_usd'],
                                'savings_usd': calc['savings_usd'],
                                'savings_cny': calc['savings_cny'],
                                'pricing_rates': calc['rates'],
                                'platform': 'antigravity'
                            })
                            
                            conv_cost_usd += calc['total_cost_usd']
                            conv_input += inp
                            conv_cached += cache
                            conv_output += out
                            conv_thoughts += thoughts
                            
            if conv_requests:
                first_time = next((r['datetime'] for r in conv_requests if r['datetime'] != 'N/A'), 'N/A')
                last_time = next((r['datetime'] for r in reversed(conv_requests) if r['datetime'] != 'N/A'), 'N/A')
                conv_obj = {
                    'conv_id': conv_id,
                    'title': meta['title'],
                    'workspace': meta['workspace'],
                    'repo': meta['repo'],
                    'platform': 'antigravity',
                    'models': sorted(list(conv_models)),
                    'total_requests': len(conv_requests),
                    'input_tokens': conv_input,
                    'cached_tokens': conv_cached,
                    'output_tokens': conv_output,
                    'thoughts_tokens': conv_thoughts,
                    'total_tokens': conv_input + conv_cached + conv_output,
                    'total_cost_usd': conv_cost_usd,
                    'total_cost_cny': conv_cost_usd * usd_to_cny,
                    'savings_usd': sum(r['savings_usd'] for r in conv_requests),
                    'savings_cny': sum(r['savings_cny'] for r in conv_requests),
                    'first_time': first_time,
                    'last_time': last_time
                }
                _AG_CONV_CACHE[cache_key] = (conv_obj, conv_requests)
                _CACHE_DIRTY = True
            else:
                continue

        conversations.append(dict(conv_obj, requests=conv_requests))
        total_requests += conv_obj['total_requests']
        total_input += conv_obj['input_tokens']
        total_cached += conv_obj['cached_tokens']
        total_output += conv_obj['output_tokens']
        total_thoughts += conv_obj['thoughts_tokens']
        
        for r in conv_requests:
            model_name = r['model']
            if model_name not in models_summary:
                models_summary[model_name] = {
                    'name': model_name,
                    'requests': 0,
                    'input_tokens': 0,
                    'cached_tokens': 0,
                    'output_tokens': 0,
                    'thoughts_tokens': 0,
                    'total_tokens': 0,
                    'total_cost_usd': 0.0,
                    'total_cost_cny': 0.0,
                    'platform': 'antigravity',
                    'pricing_rates': r.get('pricing_rates') or get_model_price_rates(model_name)
                }
            m_stat = models_summary[model_name]
            m_stat['requests'] += 1
            m_stat['input_tokens'] += r['input_tokens']
            m_stat['cached_tokens'] += r['cached_tokens']
            m_stat['output_tokens'] += r['output_tokens']
            m_stat['thoughts_tokens'] += r['thoughts_tokens']
            m_stat['total_tokens'] += r['total_tokens']
            m_stat['total_cost_usd'] += r['total_cost_usd']
            m_stat['total_cost_cny'] += r['total_cost_cny']
            
            d_str = r['datetime'].split(' ')[0]
            if d_str != "N/A":
                if d_str not in daily_summary:
                    daily_summary[d_str] = {
                        'date': d_str,
                        'input_tokens': 0,
                        'cached_tokens': 0,
                        'output_tokens': 0,
                        'total_tokens': 0,
                        'requests': 0,
                        'total_cost_usd': 0.0,
                        'total_cost_cny': 0.0
                    }
                d_stat = daily_summary[d_str]
                d_stat['requests'] += 1
                d_stat['input_tokens'] += r['input_tokens']
                d_stat['cached_tokens'] += r['cached_tokens']
                d_stat['output_tokens'] += r['output_tokens']
                d_stat['total_tokens'] += r['total_tokens']
                d_stat['total_cost_usd'] += r['total_cost_usd']
                d_stat['total_cost_cny'] += r['total_cost_cny']

    conversations.sort(key=lambda x: x['last_time'], reverse=True)
    daily_list = [daily_summary[d] for d in sorted(daily_summary.keys())]
    models_list = sorted(list(models_summary.values()), key=lambda x: x['total_cost_usd'], reverse=True)
    
    grand_total_tokens = total_input + total_cached + total_output
    grand_cost_usd = sum(m['total_cost_usd'] for m in models_list)
    grand_savings_usd = sum(c['savings_usd'] for c in conversations)
    
    grand_input_cost_usd = sum(c.get('input_cost_usd', 0) for c in [calc_cost(m['input_tokens'], m['cached_tokens'], m['output_tokens'], m['name'], usd_to_cny) for m in models_list])
    grand_cached_cost_usd = sum(c.get('cached_cost_usd', 0) for c in [calc_cost(m['input_tokens'], m['cached_tokens'], m['output_tokens'], m['name'], usd_to_cny) for m in models_list])
    grand_output_cost_usd = sum(c.get('output_cost_usd', 0) for c in [calc_cost(m['input_tokens'], m['cached_tokens'], m['output_tokens'], m['name'], usd_to_cny) for m in models_list])
    
    cache_hit_rate = round((total_cached / max(1, (total_input + total_cached))) * 100, 2)
    
    return {
        'platform': 'antigravity',
        'updated_at': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'total_conversations': len(conversations),
        'summary': {
            'total_requests': total_requests,
            'input_tokens': total_input,
            'cached_tokens': total_cached,
            'thoughts_tokens': total_thoughts,
            'output_tokens': total_output,
            'total_tokens': grand_total_tokens,
            'total_cost_usd': grand_cost_usd,
            'total_cost_cny': grand_cost_usd * usd_to_cny,
            'input_cost_usd': grand_input_cost_usd,
            'cached_cost_usd': grand_cached_cost_usd,
            'output_cost_usd': grand_output_cost_usd,
            'savings_usd': grand_savings_usd,
            'savings_cny': grand_savings_usd * usd_to_cny,
            'cache_hit_rate': cache_hit_rate
        },
        'daily': daily_list,
        'models': models_list,
        'conversations': conversations
    }

# ----------------- CC-Switch / ChatGPT Extractor -----------------
# Global memory caches for high performance
_CODEX_META_CACHE = {}
_CODEX_META_CACHE_TIME = 0
_CC_DATA_CACHE = {}
_CODEX_JSONL_CACHE = {}

def parse_codex_jsonl_session(fp, usd_to_cny=7.25):
    global _CODEX_JSONL_CACHE, _CACHE_DIRTY
    try:
        mtime = os.path.getmtime(fp)
        size = os.path.getsize(fp)
    except OSError:
        return None
        
    cache_key = (fp, mtime, size, usd_to_cny)
    file_uuid = os.path.basename(fp).replace('.jsonl', '')[-36:]
    if cache_key in _CODEX_JSONL_CACHE:
        cached_res = _CODEX_JSONL_CACHE[cache_key]
        if cached_res and isinstance(cached_res, dict) and cached_res.get('conv_id') == file_uuid:
            needs_recalc = any(
                req.get('pricing_rates') != get_model_price_rates(req.get('model'))
                for req in cached_res.get('requests', [])
            )
            if needs_recalc:
                tot_cost_usd = 0.0
                tot_savings_usd = 0.0
                for req in cached_res.get('requests', []):
                    calc = calc_cost(req.get('input_tokens', 0), req.get('cached_tokens', 0), req.get('output_tokens', 0), req.get('model'), usd_to_cny)
                    req['total_cost_usd'] = calc['total_cost_usd']
                    req['total_cost_cny'] = calc['total_cost_cny']
                    req['input_cost_usd'] = calc['input_cost_usd']
                    req['cached_cost_usd'] = calc['cached_cost_usd']
                    req['output_cost_usd'] = calc['output_cost_usd']
                    req['savings_usd'] = calc['savings_usd']
                    req['savings_cny'] = calc['savings_cny']
                    req['pricing_rates'] = calc['rates']
                    tot_cost_usd += calc['total_cost_usd']
                    tot_savings_usd += calc['savings_usd']
                cached_res['total_cost_usd'] = round(tot_cost_usd, 4)
                cached_res['total_cost_cny'] = round(tot_cost_usd * usd_to_cny, 2)
                cached_res['savings_usd'] = round(tot_savings_usd, 4)
                cached_res['savings_cny'] = round(tot_savings_usd * usd_to_cny, 2)
                _CACHE_DIRTY = True
        return cached_res
        
    sid = None
    title = None
    workspace = None
    current_model = "gpt-5.6-sol"
    requests = []
    models_set = set()
    file_dt = datetime.datetime.fromtimestamp(mtime)
    
    last_tot_usage = {}
    
    try:
        with open(fp, 'r', encoding='utf-8', errors='ignore') as jf:
            for line in jf:
                line = line.strip()
                if not line: continue
                try:
                    d = json.loads(line)
                    t = d.get('type')
                    p = d.get('payload', {})
                    entry_ts = d.get('timestamp') or (p.get('timestamp') if isinstance(p, dict) else None)
                    
                    if t == 'session_meta' and isinstance(p, dict):
                        if not sid:
                            sid = p.get('id') or p.get('session_id')
                        workspace = p.get('cwd') or workspace
                    elif t == 'turn_context' and isinstance(p, dict):
                        if p.get('model'):
                            current_model = p.get('model')
                        if p.get('cwd') and not workspace:
                            workspace = p.get('cwd')
                    elif t == 'event_msg' and isinstance(p, dict):
                        pt = p.get('type')
                        if pt == 'thread_settings_applied':
                            ts_set = p.get('thread_settings', {})
                            if ts_set.get('model'):
                                current_model = ts_set.get('model')
                        elif pt == 'user_message' and not title:
                            msg = (p.get('message') or '').strip()
                            if msg:
                                title = msg.split('\n')[0][:80]
                        elif pt == 'token_count':
                            info = p.get('info', {})
                            last_u = info.get('last_token_usage') or {}
                            tot_u = info.get('total_token_usage') or {}
                            if tot_u:
                                last_tot_usage = tot_u
                                
                            inp = last_u.get('input_tokens') or 0
                            cache = last_u.get('cached_input_tokens') or 0
                            cache_write = last_u.get('cache_write_input_tokens') or 0
                            out = last_u.get('output_tokens') or 0
                            reasoning = last_u.get('reasoning_output_tokens') or 0
                            
                            # Only record real API calls that consumed tokens
                            if inp == 0 and out == 0 and cache == 0 and cache_write == 0:
                                continue
                                
                            if inp >= cache and cache_write == 0:
                                uncached_inp = max(0, inp - cache)
                            else:
                                uncached_inp = inp + cache_write
                            models_set.add(current_model)
                            
                            dt_str = "N/A"
                            date_str = "N/A"
                            if entry_ts:
                                try:
                                    clean_ts = entry_ts.replace('Z', '+00:00')
                                    dt = datetime.datetime.fromisoformat(clean_ts).astimezone()
                                    dt_str = dt.strftime('%Y-%m-%d %H:%M:%S')
                                    date_str = dt.strftime('%Y-%m-%d')
                                except Exception:
                                    dt_str = file_dt.strftime('%Y-%m-%d %H:%M:%S')
                                    date_str = file_dt.strftime('%Y-%m-%d')
                            else:
                                dt_str = file_dt.strftime('%Y-%m-%d %H:%M:%S')
                                date_str = file_dt.strftime('%Y-%m-%d')
                                
                            calc = calc_cost(uncached_inp, cache, out, current_model, usd_to_cny)
                            
                            requests.append({
                                'idx': len(requests) + 1,
                                'datetime': dt_str,
                                'model': current_model,
                                'input_tokens': uncached_inp,
                                'cached_tokens': cache,
                                'thoughts_tokens': reasoning,
                                'output_tokens': out,
                                'total_tokens': uncached_inp + cache + out,
                                'total_cost_usd': calc['total_cost_usd'],
                                'total_cost_cny': calc['total_cost_cny'],
                                'input_cost_usd': calc['input_cost_usd'],
                                'cached_cost_usd': calc['cached_cost_usd'],
                                'output_cost_usd': calc['output_cost_usd'],
                                'savings_usd': calc['savings_usd'],
                                'savings_cny': calc['savings_cny'],
                                'pricing_rates': calc['rates'],
                                'platform': 'chatgpt'
                            })
                except Exception:
                    continue
    except Exception:
        return None
        
    if not sid:
        sid = os.path.splitext(os.path.basename(fp))[0].replace('rollout-', '')
        
    if not requests and last_tot_usage:
        inp = last_tot_usage.get('input_tokens', 0)
        cache = last_tot_usage.get('cached_input_tokens', 0)
        cache_write = last_tot_usage.get('cache_write_input_tokens', 0)
        out = last_tot_usage.get('output_tokens', 0)
        reasoning = last_tot_usage.get('reasoning_output_tokens', 0)
        if inp >= cache and cache_write == 0:
            uncached_inp = max(0, inp - cache)
        else:
            uncached_inp = inp + cache_write
        if uncached_inp > 0 or cache > 0 or out > 0:
            calc = calc_cost(uncached_inp, cache, out, current_model, usd_to_cny)
            dt_str = file_dt.strftime('%Y-%m-%d %H:%M:%S')
            requests.append({
                'idx': 1,
                'datetime': dt_str,
                'model': current_model,
                'input_tokens': uncached_inp,
                'cached_tokens': cache,
                'thoughts_tokens': reasoning,
                'output_tokens': out,
                'total_tokens': uncached_inp + cache + out,
                'total_cost_usd': calc['total_cost_usd'],
                'total_cost_cny': calc['total_cost_cny'],
                'input_cost_usd': calc['input_cost_usd'],
                'cached_cost_usd': calc['cached_cost_usd'],
                'output_cost_usd': calc['output_cost_usd'],
                'savings_usd': calc['savings_usd'],
                'savings_cny': calc['savings_cny'],
                'pricing_rates': calc['rates'],
                'platform': 'chatgpt'
            })
        
    if not requests:
        return None
        
    tot_inp = sum(r['input_tokens'] for r in requests)
    tot_cache = sum(r['cached_tokens'] for r in requests)
    tot_out = sum(r['output_tokens'] for r in requests)
    tot_thoughts = sum(r['thoughts_tokens'] for r in requests)
    tot_cost_usd = sum(r['total_cost_usd'] for r in requests)
    tot_savings_usd = sum(r['savings_usd'] for r in requests)
    
    first_time = requests[0]['datetime']
    last_time = requests[-1]['datetime']
    
    res = {
        'conv_id': sid,
        'title': title or f"ChatGPT/Codex 会话 ({sid[:8]})",
        'workspace': workspace or os.getcwd(),
        'repo': os.path.basename(workspace) if workspace else os.path.basename(os.getcwd()),
        'platform': 'chatgpt',
        'models': sorted(list(models_set)) if models_set else [current_model],
        'total_requests': len(requests),
        'input_tokens': tot_inp,
        'cached_tokens': tot_cache,
        'thoughts_tokens': tot_thoughts,
        'output_tokens': tot_out,
        'total_tokens': tot_inp + tot_cache + tot_out,
        'total_cost_usd': round(tot_cost_usd, 4),
        'total_cost_cny': round(tot_cost_usd * usd_to_cny, 2),
        'savings_usd': round(tot_savings_usd, 4),
        'savings_cny': round(tot_savings_usd * usd_to_cny, 2),
        'first_time': first_time,
        'last_time': last_time,
        'requests': requests
    }
    _CODEX_JSONL_CACHE[cache_key] = res
    _CACHE_DIRTY = True
    return res

def parse_codex_sessions_meta():
    global _CODEX_META_CACHE, _CODEX_META_CACHE_TIME
    now = time.time() if 'time' in globals() else datetime.datetime.now().timestamp()
    
    if _CODEX_META_CACHE and (now - _CODEX_META_CACHE_TIME < 10):
        return _CODEX_META_CACHE

    sessions_dir = os.path.expanduser(r"~\.codex\sessions")
    meta_map = dict(_CODEX_META_CACHE)
    if not os.path.exists(sessions_dir):
        return meta_map
        
    for root, dirs, files in os.walk(sessions_dir):
        for f in files:
            if not f.endswith('.jsonl'): continue
            sid_guess = f.replace('rollout-', '').replace('.jsonl', '')
            if sid_guess in meta_map:
                continue
            fp = os.path.join(root, f)
            try:
                with open(fp, 'r', encoding='utf-8', errors='ignore') as jf:
                    sid = None
                    title = None
                    cwd = None
                    for idx, line in enumerate(jf):
                        if idx > 15: break
                        try:
                            d = json.loads(line.strip())
                            t = d.get('type')
                            payload = d.get('payload', {})
                            if t == 'session_meta':
                                sid = payload.get('session_id') or payload.get('id')
                                cwd = payload.get('cwd')
                            elif t == 'event_msg' and payload.get('type') == 'user_message' and not title:
                                msg = (payload.get('message') or '').strip()
                                if msg:
                                    title = msg.split('\n')[0][:80]
                            elif t == 'turn_context' and not cwd:
                                cwd = payload.get('cwd')
                        except Exception:
                            continue
                    if sid:
                        meta_map[sid] = {
                            'title': title or f"ChatGPT/Codex 会话 ({sid[:8]})",
                            'workspace': cwd or os.getcwd()
                        }
            except Exception:
                continue
                
    _CODEX_META_CACHE = meta_map
    _CODEX_META_CACHE_TIME = now
    return meta_map

_CC_SWITCH_DATA_CACHE = {}
_CC_SWITCH_DATA_CACHE_TIME = {}

def parse_cc_switch_data(usd_to_cny=7.25, force=False):
    global _CC_SWITCH_DATA_CACHE, _CC_SWITCH_DATA_CACHE_TIME
    now = time.time()
    if not force and usd_to_cny in _CC_SWITCH_DATA_CACHE and (now - _CC_SWITCH_DATA_CACHE_TIME.get(usd_to_cny, 0) < 2.0):
        return _CC_SWITCH_DATA_CACHE[usd_to_cny]

    db_path = os.path.expanduser(r"~\.cc-switch\cc-switch.db")
    sessions_dir = os.path.expanduser(r"~\.codex\sessions")
    
    if not os.path.exists(db_path) and not os.path.exists(sessions_dir):
        return None
        
    meta_map = parse_codex_sessions_meta()
    
    total_requests = 0
    total_input = 0
    total_cache = 0
    total_output = 0
    total_thoughts = 0
    
    models_agg = {}
    daily_agg = {}
    convs_agg = {}
    
    # 1. Parse direct Codex sessions in ~/.codex/sessions FIRST (complete source of truth)
    jsonl_session_ids = set()
    if os.path.exists(sessions_dir):
        for root, dirs, files in os.walk(sessions_dir):
            for f in files:
                if not f.endswith('.jsonl'): continue
                fp = os.path.join(root, f)
                c_obj = parse_codex_jsonl_session(fp, usd_to_cny)
                if not c_obj: continue
                
                sid = c_obj['conv_id']
                uuid_part = f.replace('.jsonl', '')[-36:]
                jsonl_session_ids.add(sid)
                jsonl_session_ids.add(uuid_part)
                
                total_requests += c_obj['total_requests']
                total_input += c_obj['input_tokens']
                total_cache += c_obj['cached_tokens']
                total_output += c_obj['output_tokens']
                total_thoughts += c_obj['thoughts_tokens']
                
                agg_key = sid if sid not in convs_agg else uuid_part
                convs_agg[agg_key] = c_obj
                
                for r in c_obj['requests']:
                    m_key = r['model']
                    if m_key not in models_agg:
                        models_agg[m_key] = {
                            'name': m_key,
                            'requests': 0,
                            'input_tokens': 0,
                            'cached_tokens': 0,
                            'output_tokens': 0,
                            'thoughts_tokens': 0,
                            'total_tokens': 0,
                            'total_cost_usd': 0.0,
                            'total_cost_cny': 0.0,
                            'platform': 'chatgpt',
                            'pricing_rates': r['pricing_rates']
                        }
                    m_s = models_agg[m_key]
                    m_s['requests'] += 1
                    m_s['input_tokens'] += r['input_tokens']
                    m_s['cached_tokens'] += r['cached_tokens']
                    m_s['output_tokens'] += r['output_tokens']
                    m_s['thoughts_tokens'] += r['thoughts_tokens']
                    m_s['total_tokens'] += r['total_tokens']
                    m_s['total_cost_usd'] += r['total_cost_usd']
                    m_s['total_cost_cny'] += r['total_cost_cny']
                    
                    d_str = r['datetime'].split(' ')[0]
                    if d_str != "N/A":
                        if d_str not in daily_agg:
                            daily_agg[d_str] = {
                                'date': d_str,
                                'input_tokens': 0,
                                'cached_tokens': 0,
                                'output_tokens': 0,
                                'total_tokens': 0,
                                'requests': 0,
                                'total_cost_usd': 0.0,
                                'total_cost_cny': 0.0
                            }
                        d_s = daily_agg[d_str]
                        d_s['requests'] += 1
                        d_s['input_tokens'] += r['input_tokens']
                        d_s['cached_tokens'] += r['cached_tokens']
                        d_s['output_tokens'] += r['output_tokens']
                        d_s['total_tokens'] += r['total_tokens']
                        d_s['total_cost_usd'] += r['total_cost_usd']
                        d_s['total_cost_cny'] += r['total_cost_cny']

    # 2. Parse CC-Switch proxy SQLite DB for any requests NOT in JSONL files
    if os.path.exists(db_path):
        try:
            conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
            cursor = conn.cursor()
            cursor.execute("""
                SELECT request_id, session_id, app_type, model, 
                       input_tokens, cache_read_tokens, cache_creation_tokens, output_tokens,
                       CAST(input_cost_usd AS REAL), CAST(cache_read_cost_usd AS REAL), 
                       CAST(cache_creation_cost_usd AS REAL),
                       CAST(output_cost_usd AS REAL), CAST(total_cost_usd AS REAL),
                       created_at
                FROM proxy_request_logs
                ORDER BY created_at ASC
            """)
            rows = cursor.fetchall()
            conn.close()
            
            for r in rows:
                req_id, sid, app_type, model, inp, cache_read, cache_create, out, inp_c, cache_read_c, cache_create_c, out_c, cost_c, ts = r
                # Claude Code rows belong to the 'claude' platform (see parse_claude_code_data)
                if app_type == 'claude':
                    continue
                if sid and (sid in jsonl_session_ids or (len(sid) >= 36 and sid[-36:] in jsonl_session_ids)):
                    continue
                    
                inp = inp or 0
                cache_read = cache_read or 0
                cache_create = cache_create or 0
                out = out or 0
                m_key = (model or "gpt-5.6-sol").strip()
                
                # Check provider token conventions:
                # 1. Cumulative format (e.g. OpenAI): inp includes cached tokens (inp >= cache_read and cache_create == 0)
                # 2. Additive format (e.g. Anthropic/Claude): inp is disjoint non-cached tokens,
                #    cache_create is newly written cache tokens, and cache_read is read from cache.
                if inp >= cache_read and cache_create == 0:
                    uncached_inp = max(0, inp - cache_read)
                else:
                    uncached_inp = inp + cache_create
                    
                cache = cache_read
                calc = calc_cost(uncached_inp, cache, out, m_key, usd_to_cny)
                cost_usd = calc['total_cost_usd'] if (cost_c is None or cost_c == 0) else cost_c
                
                total_requests += 1
                total_input += uncached_inp
                total_cache += cache
                total_output += out
                
                if m_key not in models_agg:
                    models_agg[m_key] = {
                        'name': m_key,
                        'requests': 0,
                        'input_tokens': 0,
                        'cached_tokens': 0,
                        'output_tokens': 0,
                        'thoughts_tokens': 0,
                        'total_tokens': 0,
                        'total_cost_usd': 0.0,
                        'total_cost_cny': 0.0,
                        'platform': 'chatgpt',
                        'pricing_rates': calc['rates']
                    }
                m_s = models_agg[m_key]
                m_s['requests'] += 1
                m_s['input_tokens'] += uncached_inp
                m_s['cached_tokens'] += cache
                m_s['output_tokens'] += out
                m_s['total_tokens'] += (uncached_inp + cache + out)
                m_s['total_cost_usd'] += cost_usd
                m_s['total_cost_cny'] += cost_usd * usd_to_cny
                
                if ts:
                    dt = datetime.datetime.fromtimestamp(ts)
                    date_str = dt.strftime('%Y-%m-%d')
                    dt_str = dt.strftime('%Y-%m-%d %H:%M:%S')
                    if date_str not in daily_agg:
                        daily_agg[date_str] = {
                            'date': date_str,
                            'input_tokens': 0,
                            'cached_tokens': 0,
                            'output_tokens': 0,
                            'total_tokens': 0,
                            'requests': 0,
                            'total_cost_usd': 0.0,
                            'total_cost_cny': 0.0
                        }
                    d_s = daily_agg[date_str]
                    d_s['requests'] += 1
                    d_s['input_tokens'] += uncached_inp
                    d_s['cached_tokens'] += cache
                    d_s['output_tokens'] += out
                    d_s['total_tokens'] += (uncached_inp + cache + out)
                    d_s['total_cost_usd'] += cost_usd
                    d_s['total_cost_cny'] += cost_usd * usd_to_cny
                else:
                    dt_str = 'N/A'
                    
                s_key = sid or f"chatgpt_session_{ts}"
                if s_key not in convs_agg:
                    meta = meta_map.get(s_key, {})
                    ws = meta.get('workspace', os.getcwd())
                    convs_agg[s_key] = {
                        'conv_id': s_key,
                        'title': meta.get('title', f"ChatGPT/Codex 会话 ({s_key[:12]})"),
                        'workspace': ws,
                        'repo': os.path.basename(ws) if ws else '默认工作区',
                        'platform': 'chatgpt',
                        'models': set(),
                        'total_requests': 0,
                        'input_tokens': 0,
                        'cached_tokens': 0,
                        'output_tokens': 0,
                        'thoughts_tokens': 0,
                        'total_tokens': 0,
                        'total_cost_usd': 0.0,
                        'total_cost_cny': 0.0,
                        'savings_usd': 0.0,
                        'savings_cny': 0.0,
                        'first_time': None,
                        'last_time': None,
                        'requests': []
                    }
                c = convs_agg[s_key]
                c['models'].add(m_key)
                c['total_requests'] += 1
                c['input_tokens'] += uncached_inp
                c['cached_tokens'] += cache
                c['output_tokens'] += out
                c['total_tokens'] += (uncached_inp + cache + out)
                c['total_cost_usd'] += cost_usd
                c['total_cost_cny'] += cost_usd * usd_to_cny
                c['savings_usd'] += calc['savings_usd']
                c['savings_cny'] += calc['savings_cny']
                
                if ts:
                    if not c['first_time'] or dt_str < c['first_time']:
                        c['first_time'] = dt_str
                    if not c['last_time'] or dt_str > c['last_time']:
                        c['last_time'] = dt_str
                        
                c['requests'].append({
                    'idx': len(c['requests']) + 1,
                    'datetime': dt_str,
                    'model': m_key,
                    'input_tokens': uncached_inp,
                    'cached_tokens': cache,
                    'thoughts_tokens': 0,
                    'output_tokens': out,
                    'total_tokens': uncached_inp + cache + out,
                    'total_cost_usd': round(cost_usd, 4),
                    'total_cost_cny': round(cost_usd * usd_to_cny, 2),
                    'savings_usd': calc['savings_usd'],
                    'pricing_rates': calc['rates'],
                    'platform': 'chatgpt'
                })
        except Exception:
            pass

    convs_list = []
    for cid, c in convs_agg.items():
        if isinstance(c['models'], set):
            c['models'] = sorted(list(c['models']))
        c['total_cost_usd'] = round(c['total_cost_usd'], 2)
        c['total_cost_cny'] = round(c['total_cost_cny'], 2)
        convs_list.append(c)
    convs_list.sort(key=lambda x: x['last_time'] or '', reverse=True)

    models_list = sorted(list(models_agg.values()), key=lambda x: x['total_cost_usd'], reverse=True)
    daily_list = sorted(list(daily_agg.values()), key=lambda x: x['date'])
    
    grand_total_tokens = total_input + total_cache + total_output
    grand_cost_usd = sum(m['total_cost_usd'] for m in models_list)
    grand_savings_usd = sum(c.get('savings_usd', 0) for c in convs_list)
    cache_hit_rate = round((total_cache / max(1, (total_input + total_cache))) * 100, 2)
    
    res = {
        'platform': 'chatgpt',
        'updated_at': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'total_conversations': len(convs_list),
        'conversations': convs_list,
        'models': models_list,
        'daily': daily_list,
        'summary': {
            'total_requests': total_requests,
            'input_tokens': total_input,
            'cached_tokens': total_cache,
            'thoughts_tokens': total_thoughts,
            'output_tokens': total_output,
            'total_tokens': grand_total_tokens,
            'total_cost_usd': grand_cost_usd,
            'total_cost_cny': grand_cost_usd * usd_to_cny,
            'savings_usd': grand_savings_usd,
            'savings_cny': grand_savings_usd * usd_to_cny,
            'cache_hit_rate': cache_hit_rate
        }
    }
    _CC_SWITCH_DATA_CACHE[usd_to_cny] = res
    _CC_SWITCH_DATA_CACHE_TIME[usd_to_cny] = now
    return res

# ----------------- Claude Code Extractor -----------------
def get_claude_projects_dir():
    return os.path.expanduser(r"~\.claude\projects")

def parse_claude_jsonl_file(fp):
    """Extract raw per-API-call token rows from one Claude Code transcript (main or subagent)."""
    global _CLAUDE_JSONL_CACHE, _CACHE_DIRTY
    try:
        mtime = os.path.getmtime(fp)
        size = os.path.getsize(fp)
    except OSError:
        return None
    cached = _CLAUDE_JSONL_CACHE.get(fp)
    if cached and cached['mtime'] == mtime and cached['size'] == size:
        return cached['res']

    sid = None
    title = None
    ai_title = None
    workspace = None
    # Streamed content blocks are logged as separate lines sharing one message.id and identical usage
    calls = {}
    try:
        with open(fp, 'r', encoding='utf-8', errors='ignore') as jf:
            for line in jf:
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                if not isinstance(d, dict):
                    continue
                t = d.get('type')
                sid = sid or d.get('sessionId')
                workspace = workspace or d.get('cwd')
                if t == 'ai-title':
                    ai_title = d.get('aiTitle') or ai_title
                elif t == 'user' and not title and not d.get('isSidechain') and not d.get('isMeta'):
                    content = (d.get('message') or {}).get('content')
                    if isinstance(content, list):
                        content = next((c.get('text') for c in content if isinstance(c, dict) and c.get('type') == 'text'), None)
                    if isinstance(content, str):
                        content = content.strip()
                        if content and not content.startswith('<'):
                            title = content.split('\n')[0][:80]
                elif t == 'assistant':
                    m = d.get('message') or {}
                    u = m.get('usage') or {}
                    model = m.get('model') or ''
                    # '<synthetic>' marks locally generated error messages, not API calls
                    if not u or not model or model.startswith('<'):
                        continue
                    inp = safe_int(u.get('input_tokens'))
                    cache_write = safe_int(u.get('cache_creation_input_tokens'))
                    cache_read = safe_int(u.get('cache_read_input_tokens'))
                    out = safe_int(u.get('output_tokens'))
                    if inp == 0 and cache_write == 0 and cache_read == 0 and out == 0:
                        continue
                    details = u.get('output_tokens_details') or {}
                    dt_str = 'N/A'
                    ts = d.get('timestamp')
                    if ts:
                        try:
                            dt = datetime.datetime.fromisoformat(ts.replace('Z', '+00:00')).astimezone()
                            dt_str = dt.strftime('%Y-%m-%d %H:%M:%S')
                        except Exception:
                            pass
                    key = m.get('id') or d.get('requestId') or d.get('uuid')
                    # Anthropic input_tokens excludes cache reads/writes; writes are billed as input here
                    calls[key] = {
                        'datetime': dt_str,
                        'model': model,
                        'input_tokens': inp + cache_write,
                        'cached_tokens': cache_read,
                        'thoughts_tokens': safe_int(details.get('thinking_tokens')) if isinstance(details, dict) else 0,
                        'output_tokens': out
                    }
    except OSError:
        return None

    res = {
        'session_id': sid or os.path.splitext(os.path.basename(fp))[0],
        'title': ai_title or title,
        'workspace': workspace,
        'requests': list(calls.values())
    }
    _CLAUDE_JSONL_CACHE[fp] = {'mtime': mtime, 'size': size, 'res': res}
    _CACHE_DIRTY = True
    return res

def parse_claude_code_data(usd_to_cny=7.25):
    projects_dir = get_claude_projects_dir()
    db_path = os.path.expanduser(r"~\.cc-switch\cc-switch.db")

    sessions = {}  # session_id -> {'title', 'workspace', 'requests'}
    if os.path.exists(projects_dir):
        # Subagent transcripts live in <session>/subagents/*.jsonl and carry the parent sessionId
        for fp in glob.glob(os.path.join(projects_dir, '**', '*.jsonl'), recursive=True):
            res = parse_claude_jsonl_file(fp)
            if not res or not res['requests']:
                continue
            s = sessions.setdefault(res['session_id'], {'title': None, 'workspace': None, 'requests': []})
            s['title'] = s['title'] or res['title']
            s['workspace'] = s['workspace'] or res['workspace']
            s['requests'].extend(res['requests'])

    # CC-Switch rows for Claude whose transcript no longer exists locally
    if os.path.exists(db_path):
        try:
            conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
            rows = conn.execute("""
                SELECT session_id, model, input_tokens, cache_read_tokens, cache_creation_tokens, output_tokens, created_at
                FROM proxy_request_logs WHERE app_type = 'claude' ORDER BY created_at ASC
            """).fetchall()
            conn.close()
            for sid, model, inp, cache_read, cache_create, out, ts in rows:
                if sid in sessions and not sessions[sid].get('from_cc_switch'):
                    continue
                s_key = sid or f"claude_session_{ts}"
                s = sessions.setdefault(s_key, {'title': None, 'workspace': None, 'requests': [], 'from_cc_switch': True})
                s['requests'].append({
                    'datetime': datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S') if ts else 'N/A',
                    'model': (model or 'claude').strip(),
                    'input_tokens': (inp or 0) + (cache_create or 0),
                    'cached_tokens': cache_read or 0,
                    'thoughts_tokens': 0,
                    'output_tokens': out or 0
                })
        except Exception:
            pass

    if not sessions:
        return None

    total_input = total_cache = total_output = total_thoughts = total_requests = 0
    models_agg = {}
    daily_agg = {}
    convs_list = []

    for sid, s in sessions.items():
        raw = sorted(s['requests'], key=lambda r: r['datetime'])
        requests = []
        models_set = set()
        for raw_req in raw:
            calc = calc_cost(raw_req['input_tokens'], raw_req['cached_tokens'], raw_req['output_tokens'], raw_req['model'], usd_to_cny)
            r = dict(raw_req,
                     idx=len(requests) + 1,
                     total_tokens=raw_req['input_tokens'] + raw_req['cached_tokens'] + raw_req['output_tokens'],
                     total_cost_usd=calc['total_cost_usd'],
                     total_cost_cny=calc['total_cost_cny'],
                     input_cost_usd=calc['input_cost_usd'],
                     cached_cost_usd=calc['cached_cost_usd'],
                     output_cost_usd=calc['output_cost_usd'],
                     savings_usd=calc['savings_usd'],
                     savings_cny=calc['savings_cny'],
                     pricing_rates=calc['rates'],
                     platform='claude')
            requests.append(r)
            models_set.add(r['model'])

            m_s = models_agg.setdefault(r['model'], {
                'name': r['model'], 'requests': 0, 'input_tokens': 0, 'cached_tokens': 0,
                'output_tokens': 0, 'thoughts_tokens': 0, 'total_tokens': 0,
                'total_cost_usd': 0.0, 'total_cost_cny': 0.0,
                'platform': 'claude', 'pricing_rates': calc['rates']
            })
            aggs = [m_s]
            if r['datetime'] != 'N/A':
                d_str = r['datetime'].split(' ')[0]
                aggs.append(daily_agg.setdefault(d_str, {
                    'date': d_str, 'input_tokens': 0, 'cached_tokens': 0,
                    'output_tokens': 0, 'total_tokens': 0, 'requests': 0,
                    'total_cost_usd': 0.0, 'total_cost_cny': 0.0
                }))
            for agg in aggs:
                agg['requests'] += 1
                agg['input_tokens'] += r['input_tokens']
                agg['cached_tokens'] += r['cached_tokens']
                agg['output_tokens'] += r['output_tokens']
                agg['total_tokens'] += r['total_tokens']
                agg['total_cost_usd'] += r['total_cost_usd']
                agg['total_cost_cny'] += r['total_cost_cny']
            m_s['thoughts_tokens'] += r['thoughts_tokens']

        if not requests:
            continue
        ws = s['workspace'] or ''
        c_inp = sum(r['input_tokens'] for r in requests)
        c_cache = sum(r['cached_tokens'] for r in requests)
        c_out = sum(r['output_tokens'] for r in requests)
        c_th = sum(r['thoughts_tokens'] for r in requests)
        c_cost = sum(r['total_cost_usd'] for r in requests)
        c_sav = sum(r['savings_usd'] for r in requests)
        convs_list.append({
            'conv_id': sid,
            'title': s['title'] or f"Claude Code 会话 ({sid[:8]})",
            'workspace': ws or '默认工作区',
            'repo': os.path.basename(ws) if ws else '',
            'platform': 'claude',
            'models': sorted(models_set),
            'total_requests': len(requests),
            'input_tokens': c_inp,
            'cached_tokens': c_cache,
            'thoughts_tokens': c_th,
            'output_tokens': c_out,
            'total_tokens': c_inp + c_cache + c_out,
            'total_cost_usd': round(c_cost, 4),
            'total_cost_cny': round(c_cost * usd_to_cny, 2),
            'savings_usd': round(c_sav, 4),
            'savings_cny': round(c_sav * usd_to_cny, 2),
            'first_time': next((r['datetime'] for r in requests if r['datetime'] != 'N/A'), 'N/A'),
            'last_time': next((r['datetime'] for r in reversed(requests) if r['datetime'] != 'N/A'), 'N/A'),
            'requests': requests
        })
        total_requests += len(requests)
        total_input += c_inp
        total_cache += c_cache
        total_output += c_out
        total_thoughts += c_th

    convs_list.sort(key=lambda x: x['last_time'] or '', reverse=True)
    models_list = sorted(models_agg.values(), key=lambda x: x['total_cost_usd'], reverse=True)
    daily_list = sorted(daily_agg.values(), key=lambda x: x['date'])
    grand_cost_usd = sum(m['total_cost_usd'] for m in models_list)
    grand_savings_usd = sum(c['savings_usd'] for c in convs_list)

    return {
        'platform': 'claude',
        'updated_at': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'total_conversations': len(convs_list),
        'conversations': convs_list,
        'models': models_list,
        'daily': daily_list,
        'summary': {
            'total_requests': total_requests,
            'input_tokens': total_input,
            'cached_tokens': total_cache,
            'thoughts_tokens': total_thoughts,
            'output_tokens': total_output,
            'total_tokens': total_input + total_cache + total_output,
            'total_cost_usd': grand_cost_usd,
            'total_cost_cny': grand_cost_usd * usd_to_cny,
            'savings_usd': grand_savings_usd,
            'savings_cny': grand_savings_usd * usd_to_cny,
            'cache_hit_rate': round((total_cache / max(1, (total_input + total_cache))) * 100, 2)
        }
    }

# ----------------- Unified Multi-Platform Parser -----------------
_ALL_TOKEN_DATA_CACHE = {}
_ALL_TOKEN_DATA_CACHE_TIME = {}

def parse_all_token_data(platform='all', usd_to_cny=7.25, force=False):
    global _ALL_TOKEN_DATA_CACHE, _ALL_TOKEN_DATA_CACHE_TIME
    cache_key = (platform, usd_to_cny)
    now = time.time() if 'time' in globals() else datetime.datetime.now().timestamp()
    if not force and cache_key in _ALL_TOKEN_DATA_CACHE and (now - _ALL_TOKEN_DATA_CACHE_TIME.get(cache_key, 0) < 2.0):
        return _ALL_TOKEN_DATA_CACHE[cache_key]

    ag_data = parse_antigravity_data(usd_to_cny)
    cc_data = parse_cc_switch_data(usd_to_cny, force=force)
    claude_data = parse_claude_code_data(usd_to_cny)

    sources = {'antigravity': ag_data}
    if cc_data:
        sources['chatgpt'] = cc_data
    if claude_data:
        sources['claude'] = claude_data
    platforms_available = ['all'] + list(sources)

    if platform in sources:
        target = sources[platform]
    else:
        # Combined 'all'
        parts = list(sources.values())
        if len(parts) == 1:
            target = ag_data
        else:
            comb_convs = [c for p in parts for c in p['conversations']]
            comb_convs.sort(key=lambda x: x.get('last_time') or '', reverse=True)

            models_map = {}
            for m in [m for p in parts for m in p['models']]:
                k = m['name']
                if k not in models_map:
                    models_map[k] = dict(m)
                else:
                    models_map[k]['requests'] += m['requests']
                    models_map[k]['input_tokens'] += m['input_tokens']
                    models_map[k]['cached_tokens'] += m['cached_tokens']
                    models_map[k]['output_tokens'] += m['output_tokens']
                    models_map[k]['thoughts_tokens'] += m.get('thoughts_tokens', 0)
                    models_map[k]['total_tokens'] += m['total_tokens']
                    models_map[k]['total_cost_usd'] += m['total_cost_usd']
                    models_map[k]['total_cost_cny'] += m['total_cost_cny']
            comb_models = sorted(list(models_map.values()), key=lambda x: x['total_tokens'], reverse=True)
            
            daily_map = {}
            for d in [d for p in parts for d in p['daily']]:
                dt = d['date']
                if dt not in daily_map:
                    daily_map[dt] = dict(d)
                else:
                    daily_map[dt]['requests'] += d['requests']
                    daily_map[dt]['input_tokens'] += d['input_tokens']
                    daily_map[dt]['cached_tokens'] += d['cached_tokens']
                    daily_map[dt]['output_tokens'] += d['output_tokens']
                    daily_map[dt]['total_tokens'] += d['total_tokens']
                    daily_map[dt]['total_cost_usd'] += d['total_cost_usd']
                    daily_map[dt]['total_cost_cny'] += d['total_cost_cny']
            comb_daily = sorted(list(daily_map.values()), key=lambda x: x['date'])
            
            tot_req = sum(p['summary']['total_requests'] for p in parts)
            tot_inp = sum(p['summary']['input_tokens'] for p in parts)
            tot_cac = sum(p['summary']['cached_tokens'] for p in parts)
            tot_out = sum(p['summary']['output_tokens'] for p in parts)
            tot_th = sum(p['summary']['thoughts_tokens'] for p in parts)
            tot_tok = tot_inp + tot_cac + tot_out
            
            target = {
                'platform': 'all',
                'conversations': comb_convs,
                'models': comb_models,
                'daily': comb_daily,
                'summary': {
                    'total_requests': tot_req,
                    'input_tokens': tot_inp,
                    'cached_tokens': tot_cac,
                    'output_tokens': tot_out,
                    'thoughts_tokens': tot_th,
                    'total_tokens': tot_tok,
                    'cache_hit_rate': round((tot_cac / (tot_inp + tot_cac) * 100), 2) if (tot_inp + tot_cac) > 0 else 0
                }
            }

    grand_cost_usd = sum(m.get('total_cost_usd', 0) for m in target['models'])
    grand_cost_cny = grand_cost_usd * usd_to_cny
    target['summary']['total_cost_usd'] = round(grand_cost_usd, 2)
    target['summary']['total_cost_cny'] = round(grand_cost_cny, 2)
    
    target['total_conversations'] = len(target['conversations'])
    target['usd_to_cny'] = usd_to_cny
    target['platforms_available'] = platforms_available
    target['current_platform'] = platform
    target['updated_at'] = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    target['antigravity_dir'] = get_antigravity_dir()
    target['cc_switch_available'] = cc_data is not None
    target['claude_code_available'] = claude_data is not None

    _ALL_TOKEN_DATA_CACHE[cache_key] = target
    _ALL_TOKEN_DATA_CACHE_TIME[cache_key] = now

    save_disk_cache()

    return target

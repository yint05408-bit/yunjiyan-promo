import os, html, secrets, string, re
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from starlette.middleware.sessions import SessionMiddleware
from supabase import create_client

SESSION_SECRET = os.getenv("SESSION_SECRET", "").strip()
if len(SESSION_SECRET) < 32:
    raise RuntimeError("请在腾讯云环境变量中设置至少32字符的 SESSION_SECRET")

app = FastAPI(title="云继颜经营管理系统")
app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET,
    same_site="lax",
    https_only=os.getenv("COOKIE_SECURE", "true").lower() == "true",
    max_age=60 * 60 * 24 * 7,
)

def db():
    url = os.getenv("SUPABASE_URL", "").strip()
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    if not url or not key:
        raise RuntimeError("腾讯云环境变量缺少 SUPABASE_URL 或 SUPABASE_SERVICE_ROLE_KEY")
    return create_client(url, key)

def auth_client():
    url = os.getenv("SUPABASE_URL", "").strip()
    key = (os.getenv("SUPABASE_ANON_KEY") or os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")).strip()
    if not url or not key:
        raise RuntimeError("Supabase 登录配置不完整")
    return create_client(url, key)

def direct_commission_rate():
    try:
        rows = db().table("app_settings").select("value").eq("key", "direct_commission_rate").limit(1).execute().data or []
        if rows:
            value = rows[0].get("value")
            rate = Decimal(str(value))
            if Decimal("0") <= rate <= Decimal("0.8"):
                return rate
    except Exception:
        pass
    return Decimal("0.30")

def esc(value):
    return html.escape(str(value if value is not None else ""), quote=True)

def money(value):
    return f"¥{Decimal(str(value or 0)):.2f}"

def normalize_phone(value):
    phone = re.sub(r"[\s-]", "", str(value or ""))
    if re.fullmatch(r"1[3-9]\d{9}", phone):
        phone = "+86" + phone
    if not re.fullmatch(r"\+[1-9]\d{7,14}", phone):
        raise ValueError("手机号格式不正确")
    return phone

CSS = """
:root{--pink:#e879a7;--pink2:#fff0f5;--ink:#352b31;--muted:#8c7c84;--line:#f1e3e9;--white:#fff;--shadow:0 12px 35px rgba(139,73,101,.08)}
*{box-sizing:border-box}
body{margin:0;background:#fffafb;color:var(--ink);font:15px/1.65 -apple-system,BlinkMacSystemFont,'PingFang SC','Microsoft YaHei',sans-serif}
a{color:inherit;text-decoration:none}
.head{background:rgba(255,255,255,.94);border-bottom:1px solid var(--line);padding:0 max(20px,calc((100% - 1120px)/2));height:72px;display:flex;justify-content:space-between;align-items:center;gap:16px;position:sticky;top:0;z-index:10;backdrop-filter:blur(12px)}
.logo{font-size:21px;font-weight:800;letter-spacing:2px;color:var(--ink);display:flex;align-items:center;gap:12px}
.logo:before{content:'颜';width:42px;height:42px;border-radius:14px;background:linear-gradient(135deg,#f6a8c5,#d96b9c);display:grid;place-items:center;color:white;font-size:22px;box-shadow:0 7px 16px #e9a5bf66}
.logo small{display:block;font-size:11px;letter-spacing:1px;color:var(--muted);font-weight:400;margin-top:2px}
nav{display:flex;gap:20px;flex-wrap:wrap;font-size:13px;color:#786872}nav a:hover{color:#bd5b85}
.wrap{max-width:1120px;margin:28px auto;padding:0 20px;min-height:65vh}
.hero{margin:0 auto 24px;background:linear-gradient(115deg,#fff0f5,#fff9fb 60%,#fce5ef);border:1px solid #f8dce7;border-radius:26px;padding:38px 42px;display:flex;align-items:center;justify-content:space-between;gap:20px;overflow:hidden;min-height:190px}
.hero h1{font:700 clamp(27px,4vw,42px)/1.35 -apple-system,BlinkMacSystemFont,'PingFang SC',sans-serif;margin:0 0 12px;letter-spacing:1px;color:var(--ink)}
.hero p{color:#856d79;margin:0;line-height:1.8}
.hero-tag{background:#fff;border:1px solid #f5d5e2;border-radius:18px;padding:16px 20px;color:#c35e89;white-space:nowrap;font-weight:700}
h2{font-size:22px;margin:0 0 18px;letter-spacing:.3px}
.grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:18px}
.card{background:var(--white);border:1px solid var(--line);border-radius:18px;overflow:hidden;box-shadow:var(--shadow);transition:.18s;padding:15px;margin:0 0 18px}
.card:hover{transform:translateY(-3px);box-shadow:0 16px 35px #b96b8b18}
.card h3{font-size:15px;font-weight:700;margin:10px 0 6px;line-height:1.45}
.muted{color:var(--muted);font-size:12px}
.price{font-size:20px;font-weight:800;color:#cf5f8c;margin:10px 0}
button,.btn{display:inline-block;border:1px solid var(--pink);border-radius:10px;padding:9px 13px;background:var(--pink);color:white;cursor:pointer;font:inherit;font-size:13px;font-weight:700;transition:.2s}
button:hover,.btn:hover{background:#cf5f8c;border-color:#cf5f8c}
.gold{background:#e77ca5;border-color:#e77ca5}.light{background:#fff1f6;color:#bd5b85;border-color:#efb8ce}
input,textarea,select{display:block;width:100%;padding:12px 13px;border:1px solid var(--line);border-radius:12px;margin:7px 0 17px;font:inherit;background:white;color:var(--ink)}
input:focus,textarea:focus,select:focus{outline:0;border-color:#e9a0bd;box-shadow:0 0 0 3px #fbe8f0}
label{font-size:13px;color:#786872}
.table-wrap{overflow:auto}.table{width:100%;border-collapse:collapse;background:white}.table td,.table th{text-align:left;padding:13px 12px;border-bottom:1px solid var(--line);font-size:13px;white-space:nowrap}.table th{color:#81727a;font-weight:600;background:#fff7fa}
.notice{background:#fff7fa;border:1px solid #f4dce6;padding:15px;border-radius:12px;margin:14px 0;color:#805d6e;overflow-wrap:anywhere}
.product-img{width:100%;height:205px;object-fit:cover;border-radius:12px;background:linear-gradient(145deg,#fff1f6,#fbe4ed)}
.footer{text-align:center;color:#9a8991;padding:24px 20px 34px;font-size:12px;border-top:1px solid var(--line);background:#fff}
.inline{display:inline-block;margin:3px 5px 3px 0}.status{font-size:12px;background:#fff1f6;padding:5px 10px;border-radius:99px}
@media(max-width:900px){.grid{grid-template-columns:repeat(3,minmax(0,1fr))}.hero{padding:30px}}
@media(max-width:700px){.head{height:auto;min-height:64px;padding:10px 14px;display:block}.head nav{margin-top:9px;gap:16px}.logo{font-size:18px}.logo:before{width:38px;height:38px}.wrap{margin:16px auto;padding:0 14px}.hero{padding:25px 20px;border-radius:20px;min-height:0}.hero h1{font-size:27px}.hero-tag{display:none}.grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:11px}.card{padding:12px}.product-img{height:160px}.price{font-size:18px}}
"""

def page(title, body, request=None):
    uid = request.session.get("uid") if request else None
    nav = '<a href="/">商城首页</a><a href="/cart">购物车</a>'
    if uid:
        nav += '<a href="/member">会员中心</a><a href="/logout">退出</a>'
    else:
        nav += '<a href="/login">会员登录</a>'
    return HTMLResponse(
        f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{esc(title)}｜云继颜</title><style>{CSS}</style><body>'
        f'<header class="head"><a class="logo" href="/">云继颜<small>YUN JI YAN · BEAUTY & LIFESTYLE</small></a><nav>{nav}</nav></header>'
        f'<main class="wrap">{body}</main><footer class="footer">云继颜 · 商品销售与会员推广管理平台</footer></body></html>'
    )

def profile(request):
    uid = request.session.get("uid")
    if not uid:
        return None
    rows = db().table("profiles").select("*").eq("id", uid).limit(1).execute().data or []
    return rows[0] if rows else None

def require_member(request):
    p = profile(request)
    if not p:
        return None
    return p

def require_admin(request):
    p = profile(request)
    return p if p and p.get("role") == "admin" else None

def admin_denied(request):
    return page("需要管理员权限", '<section class="card"><h2>无权访问</h2><p>此功能仅限总部管理员使用。</p><a class="btn" href="/">返回商城</a></section>', request)

@app.get("/health")
def health():
    return {"ok": True, "service": "yunjiyan", "time": datetime.now(timezone.utc).isoformat()}

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    try:
        products = db().table("products").select("*").eq("active", True).order("created_at", desc=True).execute().data or []
    except Exception:
        products = []
    cards = ""
    for p in products:
        img = f'<img class="product-img" src="{esc(p.get("image_url"))}" alt="{esc(p.get("name"))}" loading="lazy">' if p.get("image_url") else '<div class="product-img" aria-label="商品图片"></div>'
        stock = int(p.get("stock") or 0)
        cards += (
            f'<article class="card product-card" data-category="{esc(p.get("category") or "其他")}" data-search="{esc((str(p.get("name") or "")+" "+str(p.get("description") or "")+" "+str(p.get("category") or "")).lower())}">'
            f'{img}<p class="muted">{esc(p.get("category","精选商品"))}</p>'
            f'<h3>{esc(p.get("name"))}</h3><p class="muted">{esc(p.get("description"))}</p>'
            f'<div class="price">{money(p.get("sale_price"))}</div>'
            f'<div class="muted">库存：{stock}</div><a class="btn gold" href="/product/{int(p["id"])}">查看商品</a></article>'
        )
    if not cards:
        cards = '<article class="card product-card"><h3>商品正在准备上架</h3><p class="muted">云继颜精选商品即将开放，敬请期待。</p></article>'
    body = (
        '<section class="hero"><div><h1>把喜欢的好物，带回家</h1>'
        '<p>用心挑选 · 明码标价 · 轻松选购<br>欢迎来到云继颜精选商城</p></div>'
        '<div class="hero-tag">云继颜 · 精选好物</div></section>'
        '<div class="tools" style="display:flex;gap:12px;align-items:center;margin:22px 0;flex-wrap:wrap">'
        '<input id="productSearch" type="search" placeholder="搜索商品名称或描述…" style="flex:1;min-width:220px;margin:0">'
        '<div id="productCategories" style="display:flex;gap:8px;flex-wrap:wrap">'
        '<button type="button" class="light category-filter" data-category="全部">全部</button>'
        '<button type="button" class="light category-filter" data-category="彩妆">彩妆</button>'
        '<button type="button" class="light category-filter" data-category="护肤">护肤</button>'
        '<button type="button" class="light category-filter" data-category="日用品">日用品</button>'
        '<button type="button" class="light category-filter" data-category="其他">其他</button>'
        '</div></div>'
        f'<div style="display:flex;justify-content:space-between;align-items:end;margin:26px 0 14px"><h2 style="margin:0">精选商品</h2><span id="productCount" class="muted">共 {len(products)} 件商品</span></div>'
        f'<section class="grid" id="productGrid">{cards}</section>'
        '<script>'
        '(()=>{const search=document.getElementById("productSearch");const grid=document.getElementById("productGrid");'
        'const buttons=[...document.querySelectorAll(".category-filter")];let category="全部";'
        'function apply(){const q=(search.value||"").trim().toLowerCase();let n=0;'
        'grid.querySelectorAll(".product-card").forEach(card=>{const ok=(category==="全部"||card.dataset.category===category)&&((card.dataset.search||"").includes(q));card.style.display=ok?"":"none";if(ok)n++;});'
        'document.getElementById("productCount").textContent="共 "+n+" 件商品";}'
        'search.addEventListener("input",apply);buttons.forEach(btn=>btn.addEventListener("click",()=>{category=btn.dataset.category;buttons.forEach(x=>x.classList.toggle("gold",x===btn));buttons.forEach(x=>x.classList.toggle("light",x!==btn));apply();}));'
        '})();</script>'
    )
    return page("商城首页", body, request)

@app.get("/product/{product_id}", response_class=HTMLResponse)
def product_detail(product_id: int, request: Request):
    rows = db().table("products").select("*").eq("id", product_id).eq("active", True).limit(1).execute().data or []
    if not rows:
        return page("商品不存在", '<section class="card">商品不存在或已下架。</section>', request)
    p = rows[0]
    img = f'<img class="product-img" src="{esc(p.get("image_url"))}" alt="{esc(p.get("name"))}">' if p.get("image_url") else ""
    body = (
        f'<section class="card">{img}<p class="muted">{esc(p.get("category"))}</p><h2>{esc(p.get("name"))}</h2>'
        f'<p>{esc(p.get("description"))}</p><div class="price">{money(p.get("sale_price"))}</div>'
        f'<p class="muted">库存：{int(p.get("stock") or 0) if p.get("stock") else "以客服确认为准"}</p>'
        f'<form method="post" action="/cart/add"><input type="hidden" name="product_id" value="{product_id}">'
        '<label>购买数量</label><input type="number" name="quantity" min="1" max="99" value="1" required>'
        '<button>加入购物车</button> <a class="btn light" href="/cart">查看购物车</a></form></section>'
    )
    return page("商品详情", body, request)

@app.post("/cart/add")
def cart_add(request: Request, product_id: int = Form(...), quantity: int = Form(1)):
    if quantity < 1 or quantity > 99:
        return page("加入失败", '<section class="card">购买数量必须为1至99。</section>', request)
    rows = db().table("products").select("id,active,stock").eq("id", product_id).limit(1).execute().data or []
    if not rows or not rows[0].get("active"):
        return page("加入失败", '<section class="card">商品不存在或已下架。</section>', request)
    cart = request.session.get("cart", {})
    key = str(product_id)
    cart[key] = min(99, int(cart.get(key, 0)) + quantity)
    request.session["cart"] = cart
    return RedirectResponse("/cart", status_code=303)


@app.get("/cart", response_class=HTMLResponse)
def cart_page(request: Request):
    cart = request.session.get("cart", {})
    rows_html = ""
    total = Decimal("0")
    cleaned = {}
    for key, qty in cart.items():
        try:
            pid, count = int(key), int(qty)
            if count < 1 or count > 99:
                continue
            found = db().table("products").select("*").eq("id", pid).eq("active", True).limit(1).execute().data or []
            if not found:
                continue
            item = found[0]
            subtotal = Decimal(str(item.get("sale_price") or 0)) * count
            total += subtotal
            cleaned[str(pid)] = count
            rows_html += (
                f'<tr><td>{esc(item.get("name"))}</td><td>{money(item.get("sale_price"))}</td>'
                f'<td><form method="post" action="/cart/update" class="inline"><input type="hidden" name="product_id" value="{pid}">'
                f'<input type="number" name="quantity" min="1" max="99" value="{count}" style="width:82px;margin:0"><button class="light">更新</button></form>'
                f'<form method="post" action="/cart/remove" class="inline"><input type="hidden" name="product_id" value="{pid}"><button class="light">删除</button></form></td>'
                f'<td>{money(subtotal)}</td></tr>'
            )
        except (ValueError, TypeError, InvalidOperation):
            continue
    request.session["cart"] = cleaned
    if not rows_html:
        rows_html = '<tr><td colspan="4">购物车还是空的，先去商城挑选商品吧。</td></tr>'
    action = '<a class="btn gold" href="/cart/checkout">去结算</a>' if cleaned else '<a class="btn light" href="/">继续购物</a>'
    body = (
        '<section class="card"><h2>我的购物车</h2><div class="table-wrap"><table class="table">'
        f'<tr><th>商品</th><th>单价</th><th>数量</th><th>小计</th></tr>{rows_html}</table></div>'
        f'<div class="price">合计：{money(total)}</div>{action}</section>'
    )
    return page("我的购物车", body, request)


@app.post("/cart/update")
def cart_update(request: Request, product_id: int = Form(...), quantity: int = Form(...)):
    if quantity < 1 or quantity > 99:
        return page("更新失败", '<section class="card">数量必须为1至99。</section>', request)
    cart = request.session.get("cart", {})
    if str(product_id) in cart:
        cart[str(product_id)] = quantity
    request.session["cart"] = cart
    return RedirectResponse("/cart", status_code=303)


@app.post("/cart/remove")
def cart_remove(request: Request, product_id: int = Form(...)):
    cart = request.session.get("cart", {})
    cart.pop(str(product_id), None)
    request.session["cart"] = cart
    return RedirectResponse("/cart", status_code=303)


@app.get("/cart/checkout", response_class=HTMLResponse)
def cart_checkout_page(request: Request):
    if not require_member(request):
        return RedirectResponse("/login", status_code=303)
    cart = request.session.get("cart", {})
    if not cart:
        return RedirectResponse("/cart", status_code=303)
    lines = []
    total = Decimal("0")
    for key, qty in cart.items():
        item = db().table("products").select("*").eq("id", int(key)).eq("active", True).limit(1).execute().data or []
        if not item:
            continue
        product = item[0]
        subtotal = Decimal(str(product.get("sale_price") or 0)) * int(qty)
        total += subtotal
        lines.append(f'<p>{esc(product.get("name"))} × {int(qty)}　{money(subtotal)}</p>')
    body = (
        f'<section class="card"><h2>确认订单</h2>{"".join(lines)}<div class="price">合计：{money(total)}</div>'
        '<form method="post" action="/cart/checkout"><label>收货人</label><input name="customer_name" maxlength="60" required>'
        '<label>联系电话</label><input name="customer_phone" type="tel" maxlength="30" required>'
        '<label>收货地址</label><textarea name="shipping_address" maxlength="500" required></textarea>'
        '<button>提交全部商品订单</button></form></section>'
    )
    return page("确认订单", body, request)


@app.post("/cart/checkout")
def cart_checkout(request: Request, customer_name: str = Form(...), customer_phone: str = Form(...), shipping_address: str = Form(...)):
    p = require_member(request)
    if not p:
        return RedirectResponse("/login", status_code=303)
    cart = request.session.get("cart", {})
    if not cart:
        return RedirectResponse("/cart", status_code=303)
    d = db()
    items = []
    for key, qty in cart.items():
        try:
            pid, count = int(key), int(qty)
        except (ValueError, TypeError):
            continue
        if count < 1 or count > 99:
            continue
        found = d.table("products").select("*").eq("id", pid).eq("active", True).limit(1).execute().data or []
        if not found:
            return page("订单未提交", '<section class="card">购物车中有商品已下架，请返回购物车调整。</section>', request)
        item = found[0]
        sale = Decimal(str(item.get("sale_price") or 0))
        cost = Decimal(str(item.get("cost_price") or 0))
        if sale <= 0 or cost < 0 or cost > sale:
            return page("订单未提交", '<section class="card">商品价格或成本配置异常，请联系管理员。</section>', request)
        if int(item.get("stock") or 0) > 0 and count > int(item.get("stock") or 0):
            return page("订单未提交", f'<section class="card">{esc(item.get("name"))}库存不足，请调整数量。</section>', request)
        items.append((item, count, sale, cost))
    if not items:
        return RedirectResponse("/cart", status_code=303)
    try:
        for item, count, sale, cost in items:
            d.table("orders").insert({
                "member_id": p.get("invited_by") or p["id"],
                "buyer_id": p["id"],
                "commission_rate": float(direct_commission_rate() if p.get("invited_by") else Decimal("0")),
                "customer_ref": customer_phone.strip(),
                "customer_name": customer_name.strip(),
                "customer_phone": customer_phone.strip(),
                "shipping_address": shipping_address.strip(),
                "product_id": item["id"],
                "product": item["name"],
                "quantity": count,
                "sale_amount": float(sale * count),
                "cost_amount": float(cost * count),
                "commission": 0,
                "status": "pending",
                "delivery_status": "unfulfilled",
            }).execute()
        request.session["cart"] = {}
        return page("订单已提交", '<section class="card"><h2>订单提交成功</h2><p>购物车商品已分别生成订单，等待总部审核和安排发货。</p><a class="btn" href="/member">查看我的订单</a></section>', request)
    except Exception:
        return page("订单提交失败", '<section class="card">订单提交过程中出现问题。请先联系管理员核对订单，避免重复提交。</section>', request)


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    body = (
        '<section class="card"><h2>会员登录</h2><form method="post">'
        '<label>手机号或原邮箱</label><input name="identifier" autocomplete="username" required>'
        '<label>密码</label><input name="password" type="password" autocomplete="current-password" required>'
        '<button>登录</button></form><div class="notice"><strong>还没有会员账号？</strong><p class="muted">新会员可使用推广员提供的邀请码注册。</p><form method="get" action="/register"><label>推广邀请码</label><input name="invite" maxlength="32" placeholder="请输入推广员提供的邀请码" required><button type="submit" class="light">使用邀请码注册</button></form></div><p class="muted">原邮箱账号仍可登录。</p></section>'
    )
    return page("会员登录", body, request)

@app.post("/login")
def login(request: Request, identifier: str = Form(...), password: str = Form(...)):
    try:
        value = identifier.strip()
        if "@" in value:
            credentials = {"email": value, "password": password}
        else:
            credentials = {"phone": normalize_phone(value), "password": password}
        result = auth_client().auth.sign_in_with_password(credentials)
        request.session.clear()
        request.session["uid"] = result.user.id
        return RedirectResponse("/member", status_code=303)
    except Exception:
        return page("登录失败", '<section class="card"><h2>登录失败</h2><p>请检查手机号/邮箱、密码，或确认 Supabase 已启用手机号登录。</p><a class="btn" href="/login">返回登录</a></section>', request)

@app.get("/register", response_class=HTMLResponse)
def register_page(request: Request, invite: str = ""):
    if not invite:
        return page("邀请注册", '<section class="card">请使用推广员提供的专属邀请链接注册。</section>', request)
    body = (
        f'<section class="card"><h2>加入云继颜</h2><form method="post" action="/register?invite={esc(invite)}">'
        '<label>昵称</label><input name="display_name" maxlength="40" required>'
        '<label>手机号</label><input name="phone" type="tel" inputmode="tel" autocomplete="tel" placeholder="请输入11位手机号" required>'
        '<label>密码（至少12位）</label><input name="password" type="password" minlength="12" autocomplete="new-password" required>'
        '<button>提交注册</button></form><p class="muted">无需短信验证码，请妥善保管登录密码。</p></section>'
    )
    return page("邀请注册", body, request)

@app.post("/register")
def register(request: Request, invite: str = "", display_name: str = Form(...), phone: str = Form(...), password: str = Form(...)):
    try:
        phone = normalize_phone(phone)
        if len(password) < 12:
            return page("注册失败", '<section class="card">密码至少需要12位。</section>', request)
        d = db()
        if d.table("profiles").select("id").eq("phone", phone).limit(1).execute().data:
            return page("注册失败", '<section class="card">该手机号已注册，请直接登录。</section>', request)
        invite_rows = d.table("invites").select("*").eq("code", invite.strip().upper()).eq("active", True).limit(1).execute().data or []
        if not invite_rows:
            return page("注册失败", '<section class="card">邀请码无效或已停用。</section>', request)
        auth_result = d.auth.admin.create_user({
            "phone": phone,
            "password": password,
            "phone_confirm": True,
            "user_metadata": {"display_name": display_name.strip()},
        })
        if not auth_result.user:
            raise ValueError("Auth create_user returned no user")
        d.table("profiles").insert({
            "id": auth_result.user.id,
            "display_name": display_name.strip(),
            "phone": phone,
            "role": "member",
            "invited_by": invite_rows[0]["owner_id"],
        }).execute()
        d.table("invites").update({"uses": int(invite_rows[0].get("uses", 0)) + 1}).eq("id", invite_rows[0]["id"]).execute()
        return page("注册成功", '<section class="card"><h2>注册成功</h2><p>手机号账号已创建，可直接使用手机号和密码登录。</p><a class="btn" href="/login">前往登录</a></section>', request)
    except Exception:
        return page("注册失败", '<section class="card"><h2>注册未完成</h2><p>请检查手机号是否已注册、邀请码是否有效，以及密码是否符合要求。</p><a class="btn" href="/login">返回登录</a></section>', request)

@app.get("/checkout/{product_id}", response_class=HTMLResponse)
def checkout_page(product_id: int, request: Request):
    p = require_member(request)
    if not p:
        return RedirectResponse(f"/login?next=/checkout/{product_id}", status_code=303)
    rows = db().table("products").select("*").eq("id", product_id).eq("active", True).limit(1).execute().data or []
    if not rows:
        return page("商品不可购买", '<section class="card">商品不存在或已下架。</section>', request)
    item = rows[0]
    body = (
        f'<section class="card"><h2>确认订单：{esc(item.get("name"))}</h2><p class="price">{money(item.get("sale_price"))}</p>'
        f'<form method="post" action="/checkout/{product_id}"><label>购买数量</label><input type="number" name="quantity" min="1" max="99" value="1" required>'
        '<label>收货人</label><input name="customer_name" maxlength="60" required>'
        '<label>联系电话</label><input name="customer_phone" type="tel" maxlength="30" required>'
        '<label>收货地址</label><textarea name="shipping_address" maxlength="500" required></textarea>'
        '<button>提交订单</button></form><p class="muted">订单提交后由云继颜核实并安排发货。</p></section>'
    )
    return page("确认订单", body, request)

@app.post("/checkout/{product_id}")
def checkout(request: Request, product_id: int, quantity: int = Form(...), customer_name: str = Form(...), customer_phone: str = Form(...), shipping_address: str = Form(...)):
    p = require_member(request)
    if not p:
        return RedirectResponse("/login", status_code=303)
    if quantity < 1 or quantity > 99:
        return page("订单未提交", '<section class="card">购买数量不正确。</section>', request)
    rows = db().table("products").select("*").eq("id", product_id).eq("active", True).limit(1).execute().data or []
    if not rows:
        return page("订单未提交", '<section class="card">商品已下架或不存在。</section>', request)
    item = rows[0]
    unit = Decimal(str(item.get("sale_price") or 0))
    cost = Decimal(str(item.get("cost_price") or 0))
    if unit <= 0 or cost < 0 or cost > unit:
        return page("订单暂不可提交", '<section class="card">商品价格或成本配置不正确，请联系管理员。</section>', request)
    total = unit * quantity
    total_cost = cost * quantity
    try:
        db().table("orders").insert({
            "member_id": p.get("invited_by") or p["id"],
            "buyer_id": p["id"],
            "commission_rate": float(direct_commission_rate() if p.get("invited_by") else Decimal("0")),
            "customer_ref": customer_phone.strip(),
            "customer_name": customer_name.strip(),
            "customer_phone": customer_phone.strip(),
            "shipping_address": shipping_address.strip(),
            "product_id": product_id,
            "product": item["name"],
            "quantity": quantity,
            "sale_amount": float(total),
            "cost_amount": float(total_cost),
            "commission": 0,
            "status": "pending",
            "delivery_status": "unfulfilled",
        }).execute()
        return page("订单已提交", '<section class="card"><h2>订单提交成功</h2><p>订单已进入总部审核，请在会员中心查看进度。</p><a class="btn" href="/member">查看我的订单</a></section>', request)
    except Exception:
        return page("订单提交失败", '<section class="card">订单暂时未能提交，请稍后重试或联系管理员。</section>', request)

@app.get("/member", response_class=HTMLResponse)
def member(request: Request):
    p = require_member(request)
    if not p:
        return RedirectResponse("/login", status_code=303)
    d = db()
    orders = d.table("orders").select("*").eq("buyer_id", p["id"]).order("created_at", desc=True).execute().data or []
    invites = d.table("invites").select("*").eq("owner_id", p["id"]).order("created_at", desc=True).execute().data or []
    referral_orders = d.table("orders").select("sale_amount,commission,status").eq("member_id", p["id"]).neq("buyer_id", p["id"]).eq("status", "approved").execute().data or []
    sales = sum(Decimal(str(x.get("sale_amount") or 0)) for x in referral_orders)
    commission = sum(Decimal(str(x.get("commission") or 0)) for x in referral_orders)
    payouts = d.table("payouts").select("*").eq("member_id", p["id"]).order("created_at", desc=True).execute().data or []
    reserved = sum(Decimal(str(x.get("amount") or 0)) for x in payouts if x.get("status") in {"pending", "approved", "paid"})
    available = max(Decimal("0"), commission - reserved)
    payout_rows = "".join(f'<tr><td>{money(x.get("amount"))}</td><td>{esc(x.get("status"))}</td><td>{esc(x.get("note"))}</td><td>{esc(str(x.get("created_at") or "")[:10])}</td></tr>' for x in payouts) or '<tr><td colspan="4">暂无提现记录</td></tr>'
    invite_html = "".join(
        f'<div class="notice"><strong>邀请码：{esc(x["code"])}</strong><p>邀请链接：{esc(str(request.base_url).rstrip("/"))}/register?invite={esc(x["code"])}</p><p>已使用 {int(x.get("uses") or 0)} 次</p></div>'
        for x in invites
    ) or '<p class="muted">暂时没有推广邀请码，请联系总部管理员。</p>'
    order_rows = "".join(
        f'<tr><td>{esc(x.get("product"))} × {int(x.get("quantity") or 1)}</td><td>{money(x.get("sale_amount"))}</td><td>{esc(x.get("status"))}</td><td>{esc(x.get("delivery_status"))}<br>{esc(x.get("shipping_company"))} {esc(x.get("tracking_number"))}</td><td>{esc(str(x.get("created_at") or "")[:10])}</td></tr>'
        for x in orders
    ) or '<tr><td colspan="5">暂无订单</td></tr>'
    body = (
        f'<h2>你好，{esc(p.get("display_name"))}</h2><section class="grid">'
        f'<div class="card"><span class="muted">已审核成交额</span><div class="price">{money(sales)}</div></div>'
        f'<div class="card"><span class="muted">已确认佣金</span><div class="price">{money(commission)}</div></div>'
        f'<div class="card"><span class="muted">订单数量</span><div class="price">{len(orders)}</div></div></section>'
        f'<section class="card"><h2>我的推广</h2>{invite_html}</section>'
        f'<section class="card"><h2>佣金提现</h2><p>可申请提现：<strong class="price">{money(available)}</strong></p><form method="post" action="/member/payout"><label>申请金额（元）</label><input name="amount" type="number" min="0.01" max="{available}" step="0.01" required><label>收款信息/备注</label><textarea name="note" maxlength="500" placeholder="填写收款方式及必要信息"></textarea><button {"disabled" if available <= 0 else ""}>提交提现申请</button></form><div class="table-wrap"><table class="table"><tr><th>金额</th><th>状态</th><th>备注</th><th>申请日期</th></tr>{payout_rows}</table></div></section>'
        f'<section class="card"><h2>我的订单</h2><div class="table-wrap"><table class="table"><tr><th>商品</th><th>金额</th><th>审核状态</th><th>发货状态</th><th>日期</th></tr>{order_rows}</table></div></section>'
    )
    if p.get("role") == "admin":
        body += '<a class="btn gold" href="/admin">进入总部管理后台</a>'
    return page("会员中心", body, request)

@app.post("/member/payout")
def request_payout(request: Request, amount: Decimal = Form(...), note: str = Form("")):
    p = require_member(request)
    if not p:
        return RedirectResponse("/login", status_code=303)
    if amount <= 0 or amount.as_tuple().exponent < -2:
        return page("申请失败", '<section class="card">提现金额必须大于0，最多保留两位小数。</section>', request)
    d = db()
    earned_rows = d.table("orders").select("commission").eq("member_id", p["id"]).neq("buyer_id", p["id"]).eq("status", "approved").execute().data or []
    earned = sum(Decimal(str(x.get("commission") or 0)) for x in earned_rows)
    payout_rows = d.table("payouts").select("amount,status").eq("member_id", p["id"]).execute().data or []
    reserved = sum(Decimal(str(x.get("amount") or 0)) for x in payout_rows if x.get("status") in {"pending", "approved", "paid"})
    available = max(Decimal("0"), earned - reserved)
    if amount > available:
        return page("申请失败", f'<section class="card">可提现余额不足，当前最多可申请 {money(available)}。</section>', request)
    d.table("payouts").insert({"member_id": p["id"], "amount": float(amount), "status": "pending", "note": note.strip()}).execute()
    return RedirectResponse("/member", status_code=303)


@app.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/", status_code=303)

@app.get("/admin", response_class=HTMLResponse)
def admin(request: Request):
    p = require_admin(request)
    if not p:
        return admin_denied(request)
    d = db()
    orders = d.table("orders").select("*").order("created_at", desc=True).execute().data or []
    members = d.table("profiles").select("*").order("created_at", desc=True).execute().data or []
    products = d.table("products").select("*").order("created_at", desc=True).execute().data or []
    invites = d.table("invites").select("*").order("created_at", desc=True).execute().data or []
    product_rows = "".join(
        f'<tr><td>{esc(x.get("name"))}</td><td>{money(x.get("sale_price"))}</td><td>{money(x.get("cost_price"))}</td><td>{"上架" if x.get("active") else "下架"}</td>'
        f'<td><form method="post" action="/admin/product/toggle"><input type="hidden" name="product_id" value="{int(x["id"])}">'
        f'<input type="hidden" name="active" value="{"false" if x.get("active") else "true"}"><button class="light">{"下架" if x.get("active") else "重新上架"}</button></form></td></tr>'
        for x in products
    ) or '<tr><td colspan="5">暂无商品</td></tr>'
    order_rows = ""
    for x in orders:
        order_rows += (
            f'<tr><td>#{x.get("id")}</td><td>{esc(x.get("customer_name"))}<br>{esc(x.get("customer_phone"))}</td>'
            f'<td>{esc(x.get("product"))} × {int(x.get("quantity") or 1)}</td><td>{money(x.get("sale_amount"))}</td>'
            f'<td>{esc(x.get("status"))}</td><td>{esc(x.get("delivery_status"))}</td>'
            f'<td><form class="inline" method="post" action="/admin/order"><input type="hidden" name="order_id" value="{int(x["id"])}">'
            f'<select name="status"><option value="pending" {"selected" if x.get("status")=="pending" else ""}>待审核</option>'
            f'<option value="approved" {"selected" if x.get("status")=="approved" else ""}>审核通过</option>'
            f'<option value="rejected" {"selected" if x.get("status")=="rejected" else ""}>驳回</option></select>'
            f'<select name="delivery_status"><option value="unfulfilled" {"selected" if x.get("delivery_status")=="unfulfilled" else ""}>待发货</option><option value="shipped" {"selected" if x.get("delivery_status")=="shipped" else ""}>已发货</option><option value="delivered" {"selected" if x.get("delivery_status")=="delivered" else ""}>已签收</option></select>'
            f'<input name="shipping_company" placeholder="快递公司"><input name="tracking_number" placeholder="快递单号">'
            f'<button>保存</button></form></td></tr>'
        )
    member_rows = "".join(f'<tr><td>{esc(x.get("display_name"))}</td><td>{esc(x.get("phone") or "—")}</td><td>{esc(x.get("role"))}</td><td>{esc(str(x.get("created_at") or "")[:10])}</td></tr>' for x in members)
    invite_rows = "".join(f'<tr><td>{esc(x.get("code"))}</td><td>{esc(x.get("owner_id"))}</td><td>{"启用" if x.get("active") else "停用"}</td><td>{int(x.get("uses") or 0)}</td></tr>' for x in invites)
    payouts = d.table("payouts").select("*").order("created_at", desc=True).execute().data or []
    payout_rows = "".join(
        f'<tr><td>#{int(x["id"])}</td><td>{esc(x.get("member_id"))}</td><td>{money(x.get("amount"))}</td><td>{esc(x.get("status"))}</td><td>{esc(x.get("note"))}</td><td><form method="post" action="/admin/payout" class="inline"><input type="hidden" name="payout_id" value="{int(x["id"])}"><select name="status"><option value="pending" {"selected" if x.get("status")=="pending" else ""}>待审核</option><option value="approved" {"selected" if x.get("status")=="approved" else ""}>审核通过</option><option value="rejected" {"selected" if x.get("status")=="rejected" else ""}>驳回</option><option value="paid" {"selected" if x.get("status")=="paid" else ""}>已打款</option></select><button>更新</button></form></td></tr>'
        for x in payouts
    ) or '<tr><td colspan="6">暂无提现申请</td></tr>'
    body = (
        f'<h2>总部经营后台</h2><section class="grid"><div class="card">会员人数<div class="price">{len(members)}</div></div>'
        f'<div class="card">订单数量<div class="price">{len(orders)}</div></div><div class="card">商品数量<div class="price">{len(products)}</div></div></section>'
        '<section class="card"><h2>直推销售佣金设置</h2><p class="muted">佣金仅按直接邀请关系下产生的真实商品订单计算，不按会员费、招募人数或多级下线计酬。</p>'
        '<form method="post" action="/admin/commission-rate"><label>佣金比例（0–80%，按订单毛利计算）</label>'
        f'<input name="rate" type="number" min="0" max="0.8" step="0.01" value="{float(direct_commission_rate()):.2f}" required><button>保存佣金比例</button></form></section>'
        '<section class="card"><h2>新增商品</h2><form method="post" action="/admin/product">'
        '<label>商品名称</label><input name="name" maxlength="120" required><label>分类</label><input name="category">'
        '<label>售价（元）</label><input name="sale_price" type="number" min=".01" step=".01" required>'
        '<label>供货成本（元）</label><input name="cost_price" type="number" min="0" step=".01" value="0" required>'
        '<label>库存（件）</label><input name="stock" type="number" min="0" step="1" value="0">'
        '<label>商品图片链接（可选）</label><input name="image_url" type="url"><label>商品描述</label><textarea name="description"></textarea>'
        '<button>保存并上架</button></form></section>'
        f'<section class="card"><h2>商品管理</h2><div class="table-wrap"><table class="table"><tr><th>商品</th><th>售价</th><th>成本</th><th>状态</th><th>操作</th></tr>{product_rows}</table></div></section>'
        f'<section class="card"><h2>订单审核与发货</h2><div class="table-wrap"><table class="table"><tr><th>订单</th><th>客户</th><th>商品</th><th>金额</th><th>审核</th><th>发货</th><th>操作</th></tr>{order_rows}</table></div></section>'
        f'<section class="card"><h2>生成推广邀请码</h2><form method="post" action="/admin/invite"><label>归属会员</label><select name="owner_id" required>'
        + "".join(f'<option value="{esc(m["id"])}">{esc(m.get("display_name"))}（{esc(m.get("role"))}）</option>' for m in members)
        + '</select><button>生成邀请码</button></form></section>'
        f'<section class="card"><h2>邀请码记录</h2><div class="table-wrap"><table class="table"><tr><th>邀请码</th><th>归属会员ID</th><th>状态</th><th>使用次数</th></tr>{invite_rows}</table></div></section>'
        f'<section class="card"><h2>提现申请审核</h2><div class="table-wrap"><table class="table"><tr><th>申请编号</th><th>会员ID</th><th>金额</th><th>状态</th><th>收款备注</th><th>操作</th></tr>{payout_rows}</table></div></section>'
        f'<section class="card"><h2>会员列表</h2><div class="table-wrap"><table class="table"><tr><th>昵称</th><th>手机号</th><th>角色</th><th>加入日期</th></tr>{member_rows}</table></div></section>'
    )
    return page("总部管理后台", body, request)

@app.post("/admin/commission-rate")
def set_commission_rate(request: Request, rate: Decimal = Form(...)):
    p = require_admin(request)
    if not p:
        return admin_denied(request)
    if rate < 0 or rate > Decimal("0.8"):
        return page("保存失败", '<section class="card">佣金比例必须在0至0.80之间。</section>', request)
    db().table("app_settings").upsert({
        "key": "direct_commission_rate",
        "value": float(rate),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }).execute()
    return RedirectResponse("/admin", status_code=303)


@app.post("/admin/product")
def add_product(request: Request, name: str = Form(...), category: str = Form(""), sale_price: Decimal = Form(...), cost_price: Decimal = Form(0), stock: int = Form(0), image_url: str = Form(""), description: str = Form("")):
    p = require_admin(request)
    if not p:
        return admin_denied(request)
    if sale_price <= 0 or cost_price < 0 or cost_price > sale_price or stock < 0:
        return page("商品信息错误", '<section class="card">售价、成本或库存填写不正确。</section>', request)
    db().table("products").insert({
        "name": name.strip(), "category": category.strip() or "精选商品",
        "sale_price": float(sale_price), "cost_price": float(cost_price), "stock": stock,
        "image_url": image_url.strip() or None, "description": description.strip(), "active": True,
    }).execute()
    return RedirectResponse("/admin", status_code=303)

@app.post("/admin/product/toggle")
def toggle_product(request: Request, product_id: int = Form(...), active: str = Form(...)):
    p = require_admin(request)
    if not p:
        return admin_denied(request)
    if active not in {"true", "false"}:
        return page("商品状态更新失败", '<section class="card">商品状态参数无效。</section>', request)
    rows = db().table("products").select("id").eq("id", product_id).limit(1).execute().data or []
    if not rows:
        return page("商品不存在", '<section class="card">找不到该商品。</section>', request)
    db().table("products").update({"active": active == "true", "updated_at": datetime.now(timezone.utc).isoformat()}).eq("id", product_id).execute()
    return RedirectResponse("/admin", status_code=303)


@app.post("/admin/invite")
def add_invite(request: Request, owner_id: str = Form(...)):
    p = require_admin(request)
    if not p:
        return admin_denied(request)
    d = db()
    owner = d.table("profiles").select("id").eq("id", owner_id).limit(1).execute().data or []
    if not owner:
        return page("生成失败", '<section class="card">选择的会员不存在。</section>', request)
    # 每位推广员只保留一个启用的邀请码；6位大写字母/数字，长期有效
    existing = d.table("invites").select("*").eq("owner_id", owner_id).eq("active", True).limit(1).execute().data or []
    code = ""
    for _ in range(20):
        candidate = "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(6))
        used = d.table("invites").select("id").eq("code", candidate).limit(1).execute().data or []
        if not used:
            code = candidate
            break
    if not code:
        return page("生成失败", '<section class="card">暂时无法生成唯一邀请码，请稍后重试。</section>', request)
    if existing:
        # 更新旧的长邀请码，保留原记录、归属会员和使用次数
        d.table("invites").update({"code": code, "active": True}).eq("id", existing[0]["id"]).execute()
    else:
        d.table("invites").insert({"code": code, "owner_id": owner_id, "active": True, "uses": 0}).execute()
    return RedirectResponse("/admin", status_code=303)

@app.post("/admin/payout")
def update_payout(request: Request, payout_id: int = Form(...), status: str = Form(...)):
    p = require_admin(request)
    if not p:
        return admin_denied(request)
    if status not in {"pending", "approved", "rejected", "paid"}:
        return page("更新失败", '<section class="card">提现状态参数无效。</section>', request)
    d = db()
    rows = d.table("payouts").select("*").eq("id", payout_id).limit(1).execute().data or []
    if not rows:
        return page("更新失败", '<section class="card">找不到这条提现申请。</section>', request)
    payout = rows[0]
    if payout.get("status") == "paid" and status != "paid":
        return page("更新失败", '<section class="card">已打款记录不能回退状态。</section>', request)
    d.table("payouts").update({"status": status, "reviewed_at": datetime.now(timezone.utc).isoformat()}).eq("id", payout_id).execute()
    return RedirectResponse("/admin", status_code=303)


@app.post("/admin/order")
def update_order(request: Request, order_id: int = Form(...), status: str = Form(...), delivery_status: str = Form("unfulfilled"), shipping_company: str = Form(""), tracking_number: str = Form("")):
    p = require_admin(request)
    if not p:
        return admin_denied(request)
    if status not in {"pending", "approved", "rejected"} or delivery_status not in {"unfulfilled", "shipped", "delivered"}:
        return page("更新失败", '<section class="card">订单状态参数无效。</section>', request)
    d = db()
    rows = d.table("orders").select("*").eq("id", order_id).limit(1).execute().data or []
    if not rows:
        return page("订单不存在", '<section class="card">找不到该订单。</section>', request)
    order = rows[0]
    commission_rate = Decimal(str(order.get("commission_rate") or 0))
    profit = Decimal(str(order.get("sale_amount") or 0)) - Decimal(str(order.get("cost_amount") or 0))
    commission = max(Decimal("0"), profit * commission_rate).quantize(Decimal("0.01"))
    d.table("orders").update({
        "status": status,
        "delivery_status": delivery_status,
        "shipping_company": shipping_company.strip() or None,
        "tracking_number": tracking_number.strip() or None,
        "commission": float(commission) if status == "approved" else 0,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }).eq("id", order_id).execute()
    return RedirectResponse("/admin", status_code=303)

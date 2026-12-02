import os,html
from datetime import datetime,timezone
from fastapi import FastAPI,Request,Form
from fastapi.responses import HTMLResponse,RedirectResponse
from starlette.middleware.sessions import SessionMiddleware
from supabase import create_client
app=FastAPI(title="云继颜")
app.add_middleware(SessionMiddleware,secret_key=os.environ.get("SESSION_SECRET","REPLACE_WITH_RANDOM_SECRET"),same_site="lax",https_only=True)
def db():
 u=os.getenv("SUPABASE_URL","").strip(); k=os.getenv("SUPABASE_SERVICE_ROLE_KEY","").strip()
 if not u or not k: raise RuntimeError("缺少Supabase服务端配置")
 return create_client(u,k)
def auth():
 return create_client(os.getenv("SUPABASE_URL",""),os.getenv("SUPABASE_ANON_KEY") or os.getenv("SUPABASE_SERVICE_ROLE_KEY",""))
def e(x): return html.escape(str(x or ""))
css="""*{box-sizing:border-box}body{margin:0;background:#f5f6f9;color:#202a3b;font:15px -apple-system,BlinkMacSystemFont,'PingFang SC','Microsoft YaHei',sans-serif}.head{background:#1e2a40;color:white;padding:20px max(20px,calc((100% - 1100px)/2));display:flex;justify-content:space-between;align-items:center}.logo{font-size:23px;font-weight:800}.logo small{display:block;font-size:10px;letter-spacing:3px;color:#ccd3df}nav{display:flex;gap:18px;flex-wrap:wrap}a{color:inherit;text-decoration:none}.wrap{max-width:1100px;margin:28px auto;padding:0 18px}.hero{background:linear-gradient(120deg,#202c43,#536078);color:white;padding:42px;border-radius:18px;margin-bottom:22px}.hero h1{font-size:30px;margin:0 0 12px}.hero p{line-height:1.8;color:#e1e6ee}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px}.card{background:white;border:1px solid #e8eaf0;border-radius:14px;padding:20px;margin-bottom:16px}.card h3{margin-top:0}.muted{color:#788295;font-size:13px}.price{font-size:24px;color:#a57c45;font-weight:750;margin:12px 0}button,.btn{display:inline-block;border:0;border-radius:8px;padding:11px 18px;background:#25334c;color:white;cursor:pointer}input,textarea{display:block;width:100%;padding:12px;border:1px solid #dce1e9;border-radius:8px;margin:7px 0 15px;font:inherit}label{font-size:13px}.table{width:100%;border-collapse:collapse}.table td,.table th{text-align:left;padding:12px;border-bottom:1px solid #edf0f4;font-size:13px}.footer{text-align:center;color:#8a92a0;padding:35px;font-size:12px}@media(max-width:650px){.head{display:block}.head nav{margin-top:14px}.hero{padding:26px}.hero h1{font-size:24px}}"""
def page(title,body,request=None):
 logged=bool(request and request.session.get("uid"))
 nav='<a href="/">商城</a>'+('<a href="/member">会员中心</a><a href="/logout">退出</a>' if logged else '<a href="/login">会员登录</a>')
 return HTMLResponse(f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)}｜云继颜</title><style>{css}</style><body><header class="head"><a class="logo" href="/">云继颜<small>YUN JI YAN · BEAUTY & LIFESTYLE</small></a><nav>{nav}</nav></header><main class="wrap">{body}</main><footer class="footer">云继颜 · 商品销售与会员推广管理平台</footer></body></html>')
def profile(req):
 uid=req.session.get("uid")
 if not uid:return None
 rows=db().table("profiles").select("*").eq("id",uid).limit(1).execute().data or []
 return rows[0] if rows else None
@app.get("/health")
def health():return {"ok":True,"service":"yunjiyan","time":datetime.now(timezone.utc).isoformat()}
@app.get("/")
def home(request:Request):
 try: products=db().table("products").select("*").eq("active",True).order("created_at",desc=True).execute().data or []
 except Exception: products=[]
 cards="".join(f'<article class="card"><p class="muted">{e(x.get("category","精选"))}</p><h3>{e(x.get("name"))}</h3><p class="muted">{e(x.get("description"))}</p><div class="price">¥{float(x.get("sale_price") or 0):.2f}</div><a class="btn" href="/login">登录后下单</a></article>' for x in products) or '<article class="card"><h3>商品即将上架</h3><p class="muted">云继颜精选商品正在整理中。</p></article>'
 return page("商城首页",f'<section class="hero"><h1>让好商品，遇见更多人</h1><p>商品商城 · 会员推广 · 订单跟踪 · 佣金管理</p></section><h2>精选商品</h2><section class="grid">{cards}</section>',request)
@app.get("/login")
def login_page(request:Request):
 return page("会员登录",'<section class="card"><h2>会员登录</h2><form method="post"><label>邮箱</label><input name="email" type="email" required><label>密码</label><input name="password" type="password" required><button>登录</button></form><p class="muted">请使用推广员提供的邀请码注册新会员。</p></section>',request)
@app.post("/login")
def login(request:Request,email:str=Form(...),password:str=Form(...)):
 try:
  u=auth().auth.sign_in_with_password({"email":email.strip(),"password":password}).user
  request.session["uid"]=u.id
  return RedirectResponse("/member",303)
 except Exception:return page("登录失败",'<section class="card">登录失败，请核对邮箱、密码或邮箱验证状态。<p><a href="/login">返回</a></p></section>',request)
@app.get("/register")
def register_page(request:Request,invite:str=""):
 if not invite:return page("邀请注册",'<section class="card">请使用推广员发给你的专属邀请链接注册。</section>',request)
 return page("邀请注册",f'<section class="card"><h2>加入云继颜</h2><form method="post" action="/register?invite={e(invite)}"><label>昵称</label><input name="display_name" required><label>邮箱</label><input name="email" type="email" required><label>密码（至少12位）</label><input name="password" type="password" minlength="12" required><button>提交注册</button></form></section>',request)
@app.post("/register")
def register(request:Request,invite:str="",display_name:str=Form(...),email:str=Form(...),password:str=Form(...)):
 try:
  d=db(); iv=d.table("invites").select("*").eq("code",invite.upper()).eq("active",True).limit(1).execute().data
  if not iv:return page("注册失败","<section class='card'>邀请码无效或已停用。</section>",request)
  u=auth().auth.sign_up({"email":email.strip(),"password":password}).user
  if not u:raise ValueError()
  d.table("profiles").insert({"id":u.id,"display_name":display_name.strip(),"role":"member","invited_by":iv[0]["owner_id"]}).execute()
  d.table("invites").update({"uses":int(iv[0].get("uses",0))+1}).eq("id",iv[0]["id"]).execute()
  return page("注册成功","<section class='card'><h2>注册申请已提交</h2><p>如需邮箱验证，请先完成验证后登录。</p><a class='btn' href='/login'>前往登录</a></section>",request)
 except Exception:return page("注册失败","<section class='card'>注册未完成，请检查邮箱是否已注册后重试。</section>",request)
@app.get("/member")
def member(request:Request):
 p=profile(request)
 if not p:return RedirectResponse("/login",303)
 d=db(); orders=d.table("orders").select("*").eq("member_id",p["id"]).order("created_at",desc=True).execute().data or []
 invites=d.table("invites").select("*").eq("owner_id",p["id"]).execute().data or []
 sales=sum(float(x.get("sale_amount") or 0) for x in orders); comm=sum(float(x.get("commission") or 0) for x in orders if x.get("status")=="approved")
 il="".join(f'<p>{e(request.base_url)}register?invite={e(x["code"])} · 使用{x.get("uses",0)}次</p>' for x in invites) or '<p class="muted">暂无邀请链接</p>'
 ol="".join(f'<tr><td>{e(x.get("product"))}</td><td>¥{float(x.get("sale_amount") or 0):.2f}</td><td>{e(x.get("status"))}</td></tr>' for x in orders)
 body=f'<h2>你好，{e(p.get("display_name"))}</h2><section class="grid"><div class="card">累计成交额<div class="price">¥{sales:.2f}</div></div><div class="card">已确认佣金<div class="price">¥{comm:.2f}</div></div><div class="card">订单数量<div class="price">{len(orders)}</div></div></section><section class="card"><h2>我的推广链接</h2>{il}</section><section class="card"><h2>我的订单</h2><table class="table"><tr><th>商品</th><th>金额</th><th>状态</th></tr>{ol}</table></section>'
 if p.get("role")=="admin":body+='<a class="btn" href="/admin">管理后台</a>'
 return page("会员中心",body,request)
@app.get("/logout")
def logout(request:Request):
 request.session.clear();return RedirectResponse("/",303)
@app.get("/admin")
def admin(request:Request):
 p=profile(request)
 if not p or p.get("role")!="admin":return page("无权访问","<section class='card'>仅管理员可访问。</section>",request)
 d=db(); orders=d.table("orders").select("*").order("created_at",desc=True).execute().data or []; members=d.table("profiles").select("*").order("created_at",desc=True).execute().data or []; products=d.table("products").select("*").order("created_at",desc=True).execute().data or []
 pr="".join(f'<tr><td>{e(x.get("name"))}</td><td>¥{float(x.get("sale_price") or 0):.2f}</td><td>{"上架" if x.get("active") else "下架"}</td></tr>' for x in products)
 od="".join(f'<tr><td>{e(x.get("product"))}</td><td>¥{float(x.get("sale_amount") or 0):.2f}</td><td>{e(x.get("status"))}</td></tr>' for x in orders)
 mr="".join(f'<tr><td>{e(x.get("display_name"))}</td><td>{e(x.get("role"))}</td></tr>' for x in members)
 body=f'<h2>总部管理后台</h2><section class="grid"><div class="card">会员人数<div class="price">{len(members)}</div></div><div class="card">订单笔数<div class="price">{len(orders)}</div></div><div class="card">商品数量<div class="price">{len(products)}</div></div></section><section class="card"><h2>新增商品</h2><form method="post" action="/admin/product"><label>商品名称</label><input name="name" required><label>分类</label><input name="category"><label>售价（元）</label><input name="sale_price" type="number" min=".01" step=".01" required><label>描述</label><textarea name="description"></textarea><button>保存商品</button></form></section><section class="card"><h2>商品目录</h2><table class="table"><tr><th>商品</th><th>售价</th><th>状态</th></tr>{pr}</table></section><section class="card"><h2>订单记录</h2><table class="table"><tr><th>商品</th><th>金额</th><th>状态</th></tr>{od}</table></section><section class="card"><h2>会员列表</h2><table class="table"><tr><th>昵称</th><th>角色</th></tr>{mr}</table></section>'
 return page("管理后台",body,request)
@app.post("/admin/product")
def add_product(request:Request,name:str=Form(...),category:str=Form(""),sale_price:float=Form(...),description:str=Form("")):
 p=profile(request)
 if not p or p.get("role")!="admin":return RedirectResponse("/login",303)
 db().table("products").insert({"name":name.strip(),"category":category.strip(),"sale_price":sale_price,"description":description.strip(),"active":True}).execute()
 return RedirectResponse("/admin",303)

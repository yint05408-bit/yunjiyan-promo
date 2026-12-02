# 云继颜经营管理系统（腾讯云重建版）

此分支为全新 FastAPI 版本，和旧版 `main` 分支隔离。旧版不覆盖。

## 当前功能

- 商城首页、商品详情、商品展示
- 邮箱注册与登录（Supabase Auth）
- 邀请码注册与会员中心
- 会员推广链接
- 会员为客户提交订单，填写收货人、电话、地址
- 总部商品新增、订单审核、发货状态与快递信息维护
- 订单通过审核后按订单佣金比例计算直接销售佣金
- 健康检查：`/health`

佣金只按会员本人登记的直接销售订单计算；邀请会员本身不产生佣金，不设置多层级招募返佣。

## 技术结构

- Web：FastAPI + Uvicorn
- 数据：原 Supabase 项目
- 登录：Supabase Auth
- 部署：Docker 容器，监听腾讯云注入的 `PORT`，默认 8080
- 代码分支：`tencent-rebuild`

## 腾讯云环境变量

在腾讯云服务环境变量中配置：

- `SUPABASE_URL`：原 Supabase 项目 URL
- `SUPABASE_ANON_KEY`：Supabase publishable/anon key
- `SUPABASE_SERVICE_ROLE_KEY`：Supabase secret/service_role key，仅服务端环境变量，严禁放进网页或 Git
- `SESSION_SECRET`：自行生成的随机长密钥（建议至少 32 字节随机值）

不要把任何密钥贴到聊天、截图或 GitHub。截图前遮挡环境变量的值。

## 数据库迁移

新版迁移脚本：`supabase_rebuild_migration.sql`。

该脚本是增量迁移，使用 `ADD COLUMN IF NOT EXISTS` 和 `CREATE TABLE IF NOT EXISTS`，不删除旧表或旧数据。新增或调整迁移后，需在 Supabase SQL Editor 执行最新版本，再部署代码。

## 部署说明

容器根目录 Dockerfile，容器端口使用腾讯云的 `PORT`（默认 8080）。健康检查路径为 `/health`。

## 当前开发状态

本分支仍在开发与验收中。请勿将其合并到 `main`，也不要直接切换线上生产流量。先完成数据库升级、环境变量、管理员/会员/订单端到端测试，再正式部署。

# AI + big-market MVP

这个集成版把两个项目分成两层：

- AI 项目负责用户画像、活动 SKU 精排、文案生成、实验分流
- `big-market` 负责活动上架、SKU 库存、积分账户、抽奖与兑换交易

## 当前已接通的链路

1. Python 推荐请求支持传入 `channel`、`source`、`activity_id`
2. `Supervisor` 会优先调用 `big-market` 接口获取：
   - 当前上架活动 ID
   - 活动下的 SKU 商品列表
   - 用户活动额度
   - 用户积分余额
3. AI 侧将活动 SKU 转为候选商品，并基于额度/积分/库存做优先排序
4. 若 `big-market` 不可用，系统自动回退到原有 mock 推荐链路
5. 推荐结果返回后，系统会自动记录曝光事件到特征库
6. 新增“参与活动”接口，可执行：
   - `积分兑换活动次数`
   - `执行抽奖`
   - `回流兑换/抽奖结果`

## 本地演示入口

1. 启动 big-market 本地服务，并确认活动接口监听在 `http://localhost:8091`
2. 启动 Python AI 服务：

```bash
cd python
ECOM_BIG_MARKET_ENABLED=true \
ECOM_BIG_MARKET_BASE_URL=http://localhost:8091 \
/tmp/economic-venv/bin/python main.py
```

3. 打开演示页：`http://localhost:8000/demo`
4. 页面启动时会读取 `/api/v1/demo/status`，同步默认用户、活动、渠道和 big-market 地址
5. 点击“生成推荐”，再点击推荐卡片上的“兑换并抽奖”，完成 `推荐 -> 兑换 -> 抽奖 -> 指标回流`

如果 big-market 活动查询不可用，AI 服务会把 `business_context` 降级为空对象，并继续使用本地 mock 推荐候选，方便现场讲解降级策略。

## 推荐请求示例

```bash
curl -X POST http://localhost:8000/api/v1/recommend \
  -H 'Content-Type: application/json' \
  -d '{
    "user_id": "xiaofuge",
    "scene": "activity_hub",
    "num_items": 3,
    "channel": "miniapp",
    "source": "homepage",
    "context": {
      "recent_views": ["积分商城", "抽奖活动", "手机配件"]
    }
  }'
```

## 返回结果里新增的业务上下文

- `business_context.activity_id`
- `business_context.credit_balance`
- `business_context.remaining_quota`
- `business_context.sku_count`

## Demo 状态接口

```bash
curl http://localhost:8000/api/v1/demo/status
```

该接口返回：

- `ui_available`：演示页静态资源是否存在
- `routes`：演示页、推荐、参与活动、指标接口路径
- `defaults`：页面表单默认用户、场景、渠道、活动和行为信号
- `big_market`：当前 Python 服务读取到的 big-market 开关、地址和 API 版本

## 在线执行示例

```bash
curl -X POST http://localhost:8000/api/v1/activity/participate \
  -H 'Content-Type: application/json' \
  -d '{
    "user_id": "xiaofuge",
    "activity_id": 100301,
    "sku": 101,
    "product_id": "sku:101",
    "request_id": "demo-request-id",
    "experiment_group": "treatment_llm",
    "auto_draw": true,
    "metadata": {
      "product_amount": 99
    }
  }'
```

## 手动回流示例

```bash
curl -X POST http://localhost:8000/api/v1/recommend/feedback \
  -H 'Content-Type: application/json' \
  -d '{
    "user_id": "xiaofuge",
    "request_id": "demo-request-id",
    "product_id": "sku:101",
    "activity_id": 100301,
    "sku": 101,
    "event_type": "click",
    "experiment_group": "treatment_llm"
  }'
```

## 后续可继续补的增强

- 用 MQ 把 `big-market` 行为事件回流到 AI 特征库
- 用真实商品标题/类目替换当前活动 SKU 占位名称
- 在兑换成功、抽奖成功后回写实验指标，形成增长闭环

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

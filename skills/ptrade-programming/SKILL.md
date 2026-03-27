---
name: ptrade-programming
description: |
  PTrade 量化交易编程专用 Skill。基于 PTrade 新版系统 API 文档（222页）构建，
  覆盖策略框架、行情获取、交易下单、持仓查询、融资融券、期货、技术指标等完整 API。
  当用户要写 PTrade 量化策略、问 ptrade API 参数、查函数用法、构造下单逻辑时使用此 Skill。
  触发词包括：ptrade、量化策略、量化交易、量化编程、ptrade API、order、set_universe、
  get_history、get_position、get_snapshot、融资融券、两融、期货等。
---

# PTrade 量化编程 Skill

## 文档信息

- **版本**: PTrade 新版系统 API 帮助文档 (2024/10/24)
- **来源**: ptrade-api.pdf（222页）
- **论坛**: 百果论坛 www.100apple.net

---

## 一、策略框架

### 1.1 事件函数体系

ptrade 以**事件驱动**为核心，完整生命周期如下：

```
initialize()         → 策略启动时运行一次（必选）
before_trading_start() → 每日交易前运行（可选）
handle_data()         → 每日/每分钟/每次tick触发（必选）
after_trading_end()   → 每日交易后运行（可选）
tick_data()           → Tick级盘中处理，每3秒运行一次（交易，可选）
on_order_response()    → 委托主推回调（交易，可选）
on_trade_response()   → 成交主推回调（交易，可选）
```

**必须定义的两个函数**: `initialize` + `handle_data`

### 1.2 运行频率

| 频率 | handle_data 执行时间 | 说明 |
|------|---------------------|------|
| 日线 | 每日15:00（回测）/ 券商配置（交易） | 每天运行一次 |
| 分钟 | 每分钟9:31~15:00（回测）/ 9:30~14:59（交易） | 每根分钟K线结束时运行 |
| Tick | 不适用，使用 `tick_data()` 或 `run_interval()` | 每3秒运行一次 |

### 1.3 时间窗口

```
盘前: 09:30 之前  → run_daily(time='09:15') / before_trading_start()
盘中: 09:31~15:00 → handle_data() / run_interval()
盘后: 15:30       → after_trading_end() / run_daily(time='15:10')
```

### 1.4 基础策略模板

```python
def initialize(context):
    """初始化全局变量，设置股票池（必选函数）"""
    g.security = '600570.SS'  # 标的代码：市场.代码
    g.flag = False
    set_universe(g.security)  # 设置股票池
    # set_benchmark('000300.SS')  # 可选：设置基准

def handle_data(context, data):
    """核心交易逻辑（必选函数）"""
    # data 是 dict，key=股票代码，value=BarData 对象
    # 通过 data[security]['close'] 或 data[security].price 获取当前价
    current_price = data[g.security]['close']
    log.info('当前价格: %s' % current_price)
    # 下单示例（见"交易函数"章节）
```

### 1.5 代码尾缀规则

| 市场品种 | 尾缀全称 | 简称 |
|----------|----------|------|
| 上海证券 | XSHG | SS |
| 深圳证券 | XSHE | SZ |
| 指数 | XBHS | - |
| 中金所期货 | CCFX | - |

**注意**: 函数入参中标的代码使用简称（如 `'600570.SS'`，`'000001.SZ'`）

---

## 二、设置函数（initialize 中使用）

### set_universe(security_list)
设置或更新策略股票池。`security_list` 支持单支股票（str）或列表（list[str]）。

```python
set_universe('600570.SS')  # 单支
set_universe(['600570.SS', '000001.SZ'])  # 多支
```

### set_benchmark(sids)
设置策略比较基准，默认为沪深300（`'000300.SS'`）。

```python
set_benchmark('000016.SS')  # 上证50为基准
```

### set_commission(commission_ratio=0.0003, min_commission=5.0, type="STOCK")
设置佣金费率（**仅回测**）。印花税仅卖出时收取（千分之1）。

```python
set_commission(commission_ratio=0.0003, min_commission=3.0, type='STOCK')
```

### set_fixed_slippage(fixedslippage=0.0)
固定滑点（**仅回测**）。成交价 = 委托价 ± fixedslippage/2

```python
set_fixed_slippage(fixedslippage=0.2)  # 买入10元，成交10.1元
```

### set_slippage(slippage=0.001)
比例滑点（**仅回测**）。成交价 = 委托价 ± 委托价 × slippage/2

```python
set_slippage(slippage=0.002)
```

### set_volume_ratio(volume_ratio=0.25)
设置回测成交比例（**仅回测**）。默认每周期最多成交市场可成交量的1/4。

```python
set_volume_ratio(volume_ratio=0.5)  # 改为1/2
```

### set_limit_mode(limit_mode='LIMIT')
设置是否限制成交量（**仅回测**）。`'UNLIMITED'` 为不做限制。

```python
set_limit_mode('UNLIMITED')
```

### set_yesterday_position(poslist)
设置回测初始底仓（**仅回测**）。

```python
pos = {'sid': '600570.SS', 'amount': '1000',
       'enable_amount': '600', 'cost_basis': '55'}
set_yesterday_position([pos])
```

### set_parameters(**kwargs)
设置交易策略参数（**仅交易**）。

| 参数名 | 说明 | 默认值 |
|--------|------|--------|
| `holiday_not_do_before` | 节假日不执行 before_trading_start | 0执行/1不执行 |
| `tick_data_no_l2` | tick_data 不含逐笔委托/成交 | 0包含/1不含 |
| `receive_other_response` | 接收非本交易主推 | 0否/1是 |
| `receive_cancel_response` | 接收撤单主推 | 0否/1是 |
| `not_restart_trade` | 交易时间段服务器重启不再拉起 | 0拉起/1不拉 |
| `server_restart_not_do_before` | 服务器重启不再执行 before_trading_start | 0执行/1不执行 |

```python
set_parameters(not_restart_trade='1', receive_other_response='1')
```

### set_email_info(email_address, smtp_code, email_subject)
设置邮件通知（**仅交易**，仅支持QQ邮箱）。

```python
set_email_info('123456@qq.com', 'ABCD1234', '【PTrade策略异常提醒】')
```

---

## 三、定时函数

### run_daily(context, func, time='9:31')
在指定时间（每日）运行函数，在 `initialize()` 中调用。

```python
def initialize(context):
    run_daily(context, get_finance, time='9:15')

def get_finance(context):
    re = get_fundamentals(g.security, 'balance_statement', 'total_assets')
    log.info(re)
```

**注意**: 交易中定时任务线程数限制为5，`run_daily` 和 `run_interval` 累计不超过5次。

### run_interval(context, func, seconds=10)
以设定秒数为间隔运行函数，在 `initialize()` 中调用。

```python
def initialize(context):
    run_interval(context, interval_handle, seconds=10)

def interval_handle(context):
    snapshot = get_snapshot(g.security)
    log.info(snapshot)
```

**注意**: 最小间隔：期货1秒，其他策略3秒。

---

## 四、行情数据获取

### 4.1 历史行情 — get_history()

```python
get_history(count, frequency='1d', field='close',
           security_list=None, fq=None, include=False,
           fill='nan', is_dict=False)
```

**参数详解**:
- `count`: K线数量（int，必填）
- `frequency`: `'1d'`日线 `'1m'`分钟线 `'5m'` `'15m'` `'30m'` `'60m'` `'120m'` `'1w'`周 `'mo'`月 `'1q'`季 `'1y'`年
- `field`: `'open'` `'high'` `'low'` `'close'` `'volume'` `'money'` `'price'` 或列表
  - 日线额外字段: `'is_open'` `'preclose'` `'high_limit'` `'low_limit'` `'unlimited'`
- `security_list`: 股票代码列表或字符串，不填则用股票池
- `fq`: 复权类型 `None`不复权 `'pre'`前复权 `'post'`后复权 `'dypre'`动态前复权
- `include`: 是否包含当前周期 `True/False`
- `fill`: `'pre'`用上一分钟数据填充 `'nan'`填NaN（仅交易有效）
- `is_dict`: `True`返回字典格式（更快）

**返回**: 单只股票（str）返回 `pandas.Series`；多只股票返回 `pandas.DataFrame`（索引 datetime，列 code/字段）或字典格式。

```python
# 获取过去5天收盘价
his = get_history(5, '1d', 'close', g.security)
avg_price = his.mean()  # 平均价

# 获取过去5分钟成交量（分钟级）
his1 = get_history(10, '1m', 'volume')

# 多字段
df = get_history(2, '1d', ['open', 'close'], g.security)
```

### 4.2 历史行情 — get_price()

```python
get_price(security, start_date=None, end_date=None,
           frequency='1d', fields=None, fq=None,
           count=None, is_dict=False)
```

**特点**: 与 `get_history` 相比，支持 `start_date`/`end_date` 时间范围入参（但不能与 count 同时用）。

```python
# 方式1：用 start_date + end_date
df = get_price('600570.SS', start_date='20170201',
               end_date='20170213', frequency='1d')

# 方式2：用 count（不能同时用 start_date）
df = get_price('600570.SS', end_date='20150131',
               frequency='daily', count=10)
```

### 4.3 实时快照 — get_snapshot()

```python
get_snapshot(security)  # security: str 或 list[str]
```

**仅交易模块**。返回 dict，key=股票代码，value=快照信息。

**重要字段**:
| 字段 | 说明 | 字段 | 说明 |
|------|------|------|------|
| `last_px` | 最新价 | `bid_grp` | 委买档位 {档位: [价格,量,笔数,队列]} |
| `high_px` | 最高价 | `offer_grp` | 委卖档位 |
| `low_px` | 最低价 | `open_px` | 今开盘价 |
| `business_amount` | 总成交量 | `up_px` | 涨停价 |
| `business_balance` | 总成交额 | `down_px` | 跌停价 |
| `px_change_rate` | 涨跌幅 | `vol_ratio` | 量比 |
| `trade_status` | 交易状态 | `pe_rate` | 动态市盈率 |

```python
def handle_data(context, data):
    snap = get_snapshot(g.security)
    last_price = snap[g.security]['last_px']
    bid1_price = snap[g.security]['bid_grp'][1][0]  # 买一价
    bid1_vol   = snap[g.security]['bid_grp'][1][1]  # 买一量
```

### 4.4 档位行情 — get_gear_price()

```python
get_gear_price(sids)  # 仅交易
```

返回各档位委买/委卖价格。结构: `{'bid_grp': {1: [价格,委托量,委托笔数], ...}, 'offer_grp': {...}}`

```python
gear = get_gear_price('600570.SS')
bid1 = gear['bid_grp'][1][0]  # 买一价
```

### 4.5 逐笔委托 — get_individual_entrust()

```python
get_individual_entrust(stocks=None, data_count=50,
                       start_pos=0, search_direction=1, is_dict=False)
```
**仅交易**，需开通 Level2。

### 4.6 逐笔成交 — get_individual_transaction()

```python
get_individual_transaction(stocks=None, data_count=50,
                          start_pos=0, search_direction=1, is_dict=False)
```

### 4.7 分时成交 — get_tick_direction()

```python
get_tick_direction(symbols=None, query_date=0, data_count=50, is_dict=False)
```

---

## 五、证券信息查询

### 5.1 名称 — get_stock_name()

```python
get_stock_name(stocks)  # 支持 str 或 list[str]
# 返回: {'600570.SS': '恒生电子', '000001.SZ': '平安银行'}
```

### 5.2 基础信息 — get_stock_info()

```python
get_stock_info(stocks, field=None)
# field: 'stock_name' / 'listed_date' / 'de_listed_date'
# 返回: {'600570.SS': {'stock_name': '恒生电子', 'listed_date': '2003-12-16', ...}}
```

### 5.3 ST/停牌/退市状态 — get_stock_status()

```python
get_stock_status(stocks, query_type='ST', query_date=None)
# query_type: 'ST' / 'HALT' / 'DELISTING' / 'DELISTING_SORTING'
# 返回: {'600397.SS': False, '000001.SZ': True}
```

```python
# 过滤ST股票
st_status = get_stock_status(stocks_list, 'ST')
filter_stocks = [s for s in stocks_list if st_status.get(s) is not True]
```

### 5.4 所属板块 — get_stock_blocks()

```python
get_stock_blocks(stock_code)
# 返回: {'GN': [['003596.XBHS','融资融券'],...], 'HY': [...], 'DY': [...]}
```

### 5.5 指数成分股 — get_index_stocks()

```python
get_index_stocks(index_code, date=None)
# index_code: '000300.SS' 或 '000300.XBHS'（沪深300）
# date: 'YYYYMMDD'，不填默认当前日期
```

```python
stocks = get_index_stocks('000300.XBHS')
set_universe(stocks)  # 将沪深300设为股票池
```

### 5.6 行业成分股 — get_industry_stocks()

```python
get_industry_stocks(industry_code)  # 尾缀.XBHS，如 'A01000.XBHS'（农业）
```

### 5.7 除权除息 — get_stock_exrights()

```python
get_stock_exrights(stock_code, date=None)
# 返回 DataFrame，含每股送股、配股、分红、复权因子等
```

### 5.8 财务数据 — get_fundamentals()

```python
get_fundamentals(security, table, fields=None, date=None,
                 start_year=None, end_year=None,
                 report_types=None, merge_type=None, is_dataframe=False)
```

**table 名称**:

| 表名 | 内容 |
|------|------|
| `valuation` | 估值数据 |
| `balance_statement` | 资产负债表 |
| `income_statement` | 利润表 |
| `cashflow_statement` | 现金流量表 |
| `growth_ability` | 成长能力指标 |
| `profit_ability` | 盈利能力指标 |
| `eps` | 每股指标 |
| `operating_ability` | 营运能力指标 |
| `debt_paying_ability` | 偿债能力指标 |

```python
import time

def before_trading_start(context, data):
    # 按日期查询：回测中 date 默认取回测日，研究/交易中取当天
    data = get_fundamentals('600570.SS', 'balance_statement',
                           fields='total_assets', date='20180628')
    # 按年份查询（需同时传 start_year 和 end_year）
    data = get_fundamentals('600570.SS', 'balance_statement',
                           fields='total_assets', start_year='2013',
                           end_year='2015', report_types='4')
    time.sleep(0.01)  # 限流：每秒不超过100次调用
```

---

## 六、交易函数

### 6.1 下单函数一览

| 函数 | 说明 | 场景 |
|------|------|------|
| `order(security, amount, limit_price=None)` | 指定股数买入/卖出 | 回测/交易 |
| `order_target(security, amount)` | 目标持仓达到指定股数 | 回测/交易 |
| `order_value(security, value)` | 按金额买入 | 回测/交易 |
| `order_target_value(security, value)` | 目标市值达到指定金额 | 回测/交易 |
| `order_market(security, amount, limit_price=None)` | 市价委托（带保护限价） | 仅交易 |
| `order_tick(security, amount, direction)` | Tick级快速下单 | 仅交易 |
| `cancel_order(order_id)` | 撤单 | 回测/交易 |
| `cancel_order_ex(entrust_no)` | 按委托编号撤单 | 仅交易 |

### 6.2 详细说明

#### order() — 股数下单（最常用）

```python
order(security, amount, limit_price=None)
```

- `security`: 标的代码（如 `'600570.SS'`）
- `amount`: 正数买入，负数卖出（对应股数）
- `limit_price`: 选填；不传时回测用收盘价成交，交易用快照最新价报单（如快照获取失败会委托失败）

**回测注意**: 每天结束时会自动取消所有未完成订单。

```python
order('600570.SS', 100)             # 买入100股（市价/收盘价）
order('600570.SS', -100)            # 卖出100股
order('600570.SS', 1000, limit_price=38.5)  # 限价买入38.5元
# 逆回购（国债逆回购，卖出方向）
order('131810.SZ', -10)  # 逆回购，amount 需>=10张（1000元）
```

#### order_target() — 目标持仓

```python
order_target(security, amount)
```
将持仓调整为指定股数（全买/全卖/调仓）。

```python
order_target('600570.SS', 0)   # 清仓
order_target('600570.SS', 1000)  # 持有1000股（自动计算差额）
```

#### order_value() — 金额下单

```python
order_value(security, value)
```
用指定金额买股票（尽量接近，不保证精确）。

```python
order_value('600570.SS', context.portfolio.cash)  # 全仓买入
```

#### order_target_value() — 目标市值

```python
order_target_value(security, value)
```
将持仓市值调整为指定金额。

#### order_market() — 市价委托（仅交易）

```python
order_market(security, amount, limit_price=None)
```
市价报单，`limit_price` 为保护限价（防止滑移过大）。

#### order_tick() — Tick快速下单（仅交易）

```python
order_tick(security, amount, direction)
```
- `direction`: 1=买，2=卖（按档位价格下单）

```python
order_tick('600570.SS', 100, 1)  # 按买一价快速买入100股
```

#### cancel_order() — 撤单

```python
cancel_order(order_id)  # order_id 为 Order 对象的 order_id
# 返回 Order 对象
```

```python
# 获取所有挂单
open_orders = get_open_orders()
for o in open_orders:
    log.info('撤单: %s' % o)
    cancel_order(o.order_id)
```

#### order_market() — 市价委托（仅交易）

```python
order_market(security, amount, market_type, limit_price=None)
```

- `security`: 标的代码
- `amount`: 正数买入，负数卖出（**逆回购方向为负**）
- `market_type`（必填）: 市价委托类型
  - **上证**支持：`0`（对手方最优价）/ `1`（最优五档转限价）/ `2`（本方最优价）/ `4`（最优五档转撤销）
  - **深证**支持：`0` / `2` / `3`（即时成交剩余撤销）/ `4` / `5`（全额成交或撤单）
- `limit_price`: **上证必填**（保护限价）；深证选填

```python
# 上证：对手方最优价，保护限价35元
order_market('600570.SS', 100, 0, limit_price=35)
# 深证：全额成交或撤单
order_market('000001.SZ', 100, 5)
# 逆回购
order_market('204001.SZ', -10, 0)  # 10张=1000元
```

#### order_target_value() — 目标市值

```python
order_target_value(security, value, limit_price=None)
```
将持仓市值调整为指定金额（全买/全卖/调仓）。

```python
order_target_value('600570.SS', 0)     # 清仓
order_target_value('600570.SS', 10000)   # 持仓市值达到1万元
```

#### order_tick() — Tick快速下单（仅交易，tick_data 中用）

```python
order_tick(sid, amount, priceGear='1', limit_price=None)
```
- `priceGear`: 档位字符串，如 `'1'` 买一档 / `'-2'` 卖二档
- `limit_price`: 有此参数时优先用它，忽略档位

```python
def tick_data(context, data):
    cur = data[security]['tick']
    bid1 = cur['bid_grp'][1][0]   # 买一价
    if bid1 > 56:
        order_tick(g.security, -100, '-1')   # 按卖一价卖出
        order_tick(g.security, 100, limit_price=56.5)  # 指定价格买
```

#### cancel_order() / cancel_order_ex() — 撤单

```python
cancel_order(order_id)       # 按 Order 对象或 order_id 撤单（回测/交易）
cancel_order_ex(order_param)   # 按 get_all_orders() 返回的字典撤单（仅交易）
```

```python
# 获取所有未完成订单并撤单
for o in get_open_orders():
    cancel_order(o.order_id)

# 遍历当日账户全部订单，撤已报/部成状态
for _order in get_all_orders():
    if _order['status'] in ['2', '7']:
        cancel_order_ex(_order)
```

#### 委托状态码（status）

| status | 含义 |
|--------|------|
| `'0'` | 未报 | `'1'` | 待报 | `'2'` | 已报 |
| `'3'` | 已报待撤 | `'4'` | 部成待撤 | `'5'` | 部撤 |
| `'6'` | 已撤 | `'7'` | 部成 | `'8'` | 已成 | `'9'` | 废单 |



| 品种 | 价格小数位 |
|------|-----------|
| 可转债、ETF、LOF | 3位小数 |
| 股票 | 2位小数 |
| 股指期货 | 1位小数 |

**必须对 `limit_price` 进行处理，否则委托失败！**

```python
def round_price(price, security):
    """根据品种处理价格小数位"""
    if security.endswith('.SS') or security.endswith('.SZ'):
        return round(price, 2)
    elif 'CCFX' in security:
        return round(price, 1)
    else:
        return round(price, 3)

order(g.security, 100, limit_price=round_price(38.567, g.security))
```

---

## 七、持仓查询

### 7.1 Position 对象

通过 `get_position()` / `get_positions()` 返回。

```python
# Position 对象属性
position.sid          # 标的代码
position.amount       # 持有数量
position.enable_amount # 可用数量
position.cost_basis   # 持仓成本
position.last_sale_price  # 最新价
position.business_type # 业务类型
```

### 7.2 获取持仓

```python
# 单只标的持仓
get_position(security)  # 返回 Position 对象

# 多只标的持仓
get_positions(security)   # 返回 dict[str: Position]

# 当前账户所有持仓
get_all_positions()      # 返回 list[dict]（仅交易）
```

```python
def handle_data(context, data):
    pos = get_position(g.security)
    if pos and pos.amount > 0:
        log.info('持有 %s 共 %d 股，成本 %.2f' % (
            g.security, pos.amount, pos.cost_basis))

    # 遍历所有持仓
    all_pos = get_positions(g.security)
    for code, p in all_pos.items():
        if p.amount > 0:
            log.info('%s: 持有 %d 股' % (code, p.amount))
```

### 7.3 context.portfolio

```python
context.portfolio.cash           # 可用资金
context.portfolio.portfolio_value # 总资产
context.portfolio.positions      # 所有持仓 dict（key=股票代码）
```

---

## 八、融资融券

### 8.1 担保品交易

```python
margin_trade(security, amount)  # 担保品买入（回测/交易）
```

### 8.2 融资买入

```python
margincash_open(security, amount, price=None)  # 融资买入
margincash_close(security, amount, price=None)  # 卖券还款
margincash_direct_refund(security, amount)     # 直接还款
```

### 8.3 融券卖出

```python
marginsec_open(security, amount, price=None)  # 融券卖出
marginsec_close(security, amount, price=None)  # 买券还券
marginsec_direct_refund(security, amount)     # 直接还券
```

### 8.4 查询类

```python
get_margincash_stocks()           # 可融资标的列表
get_marginsec_stocks()            # 可融券标的列表
get_margin_contract()             # 融资融券合约
get_margin_asset()                # 融资融券账户资产
get_assure_security_list()         # 担保证券列表
get_margincash_open_amount()      # 融资可用额度
get_marginsec_open_amount()       # 融券可用额度
```

---

## 九、期货

### 9.1 交易

```python
buy_open(security, amount, price=None)    # 买入开仓
sell_close(security, amount, price=None)  # 卖出平仓
sell_open(security, amount, price=None)   # 卖出开仓
buy_close(security, amount, price=None)  # 买入平仓
```

### 9.2 查询

```python
get_instruments(security)            # 期货合约信息
get_dominant_contract(code)        # 获取主力合约
get_margin_rate(security)           # 获取保证金率（仅回测）
set_margin_rate(security, rate)     # 设置保证金率（仅回测）
set_future_commission(commission)   # 设置期货佣金（仅回测）
```

---

## 十、技术指标

### 10.1 MACD

```python
get_MACD(security, fast_period=12, slow_period=26, signal_period=9,
          field='close', is_dict=False)
```

返回字段: `macd`（DIF）、`macd_signal`（DEA）、`macd_hist`（柱状图）

### 10.2 KDJ

```python
get_KDJ(security, fast_k_period=9, fast_d_period=3,
         slow_k_period=3, is_dict=False)
```

返回字段: `slow_k`（K值）、`slow_d`（D值）、`slow_j`（J值）

### 10.3 RSI

```python
get_RSI(security, timeperiod=14, is_dict=False)
```

### 10.4 CCI

```python
get_CCI(security, timeperiod=14, is_dict=False)
```

---

## 十一、风控与工具

### check_limit()
判断是否涨跌停（**仅回测/交易**）。

```python
check_limit(security)  # 返回 'HIGH_LIMIT' / 'LOW_LIMIT' / None
```

```python
# 避免买涨停股
if check_limit(g.security) is None:
    order(g.security, 100)
```

### log()
输出日志。

```python
log.info('当前价格: %s' % price)
log.warn('警告信息')
log.error('错误信息')
```

### is_trade()
判断当前是否在交易时间内。

```python
if is_trade():
    order(g.security, 100)
```

### get_frequency()
获取策略频率。

```python
freq = get_frequency()  # 返回 'daily' / 'minute' / 'tick'
```

### send_email() / send_qywx()
发送邮件或企业微信通知（**仅交易**）。

---

## 十二、交易日期工具

```python
get_trading_day(day)              # 当前时间 ± N 天后的交易日
get_trade_days(start_date, end_date)  # 指定范围交易日
get_all_trades_days(date=None)    # 某日期之前所有交易日
get_trading_day_by_date(date, day=0)  # 指定日期±N天的交易日
```

```python
# 获取后一天的交易日期
next_day = get_trading_day(1)
# 获取前一天的交易日期
prev_day = get_trading_day(-1)
# 获取回测日期往前10个交易日
trading_days = get_trade_days(count=10)
```

---

## 十三、实用策略模板

### 13.1 双均线策略（日线）

```python
def initialize(context):
    g.security = '600570.SS'
    set_universe(g.security)

def handle_data(context, data):
    sid = g.security
    # 过去5天收盘价
    df = get_history(5, '1d', 'close', sid, fq=None, include=False)
    ma5 = df['close'].mean()
    ma10 = get_history(10, '1d', 'close', sid, fq=None, include=False)['close'].mean()

    cur_price = data[sid]['close']

    if cur_price > ma5 and data[sid]['close'] > ma10:
        # 金叉：买入
        order_value(sid, context.portfolio.cash)
        log.info('买入 %s，价格 %.2f' % (sid, cur_price))
    elif cur_price < ma5 and data[sid]['close'] < ma10:
        # 死叉：卖出
        if get_position(sid).amount > 0:
            order_target(sid, 0)
            log.info('卖出 %s，价格 %.2f' % (sid, cur_price))
```

### 13.2 定时买策略（每日固定时间）

```python
def initialize(context):
    g.security = '600570.SS'
    set_universe(g.security)
    run_daily(context, daily_buy, time='14:30')

def daily_buy(context):
    snap = get_snapshot(g.security)
    cur_price = snap[g.security]['last_px']
    # 条件：价格低于38元则买入
    if cur_price < 38.0:
        order_value(g.security, context.portfolio.cash)
        log.info('定时买入: %.2f' % cur_price)

def handle_data(context, data):
    pass
```

### 13.3 选股+轮动策略（每日调仓）

```python
def initialize(context):
    g.stocks = []       # 初始股票池
    g.target_num = 5    # 持仓数量
    set_universe(get_index_stocks('000300.XBHS'))  # 候选沪深300

def before_trading_start(context, data):
    # 候选股票列表
    candidates = list(context.portfolio.positions.keys())
    if not candidates:
        candidates = g.stocks if g.stocks else get_index_stocks('000300.XBHS')

    # 计算涨跌跌幅，筛选前5名
    scores = {}
    for s in candidates:
        snap = get_snapshot(s)
        if snap and snap.get(s):
            scores[s] = snap[s].get('px_change_rate', 0)

    # 取涨幅最大的前N只
    sorted_stocks = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    g.target = [s for s, _ in sorted_stocks[:g.target_num]]

def handle_data(context, data):
    # 调仓逻辑：不在目标列表的卖出，在列表但持仓不足的买入
    for s in list(context.portfolio.positions.keys()):
        if s not in g.target:
            order_target(s, 0)

    for s in g.target:
        order_target(s, 100)  # 每只持有100股
```

### 13.4 可转债低溢价策略（仅交易）

```python
def initialize(context):
    run_daily(context, filter_cb, time='9:35')

def filter_cb(context):
    # 获取可转债列表
    cb_list = get_cb_list()
    cb_infos = get_cb_info()  # 返回 DataFrame

    # 筛选条件：溢价率 < 10%，价格 < 120元
    buy_list = []
    for _, row in cb_infos.iterrows():
        if row.get('premium_rate', 999) < 10 and row.get('close', 999) < 120:
            buy_list.append(row['bond_code'])

    g.cb_list = buy_list[:5]

def handle_data(context, data):
    if not hasattr(g, 'cb_list'):
        return
    for cb in g.cb_list:
        pos = get_position(cb)
        if pos and pos.amount > 0:
            continue  # 已持有
        order(cb, 10)  # 买10张
```

---

## 十四、常见错误与最佳实践

### 1. 市价委托失败
- **原因**: 未传 `limit_price`（部分券商要求传保护限价）
- **解决**: 使用 `order_market(security, amount, limit_price=当前价*1.01)`

### 2. 限价小数位不对
- **原因**: 可转债/ETF 传了股票格式的价格（2位小数）
- **解决**: 见 6.3 节的 `round_price()` 函数

### 3. 回测数据不准
- **原因**: `get_history` 停牌日返回前一日数据（成交量=0）
- **解决**: `df[df['volume'] > 0]` 过滤停牌日

### 4. 未来函数风险
- `get_stock_blocks()`、`get_industry_stocks()` 获取的是**当下**数据，回测中会"偷看"未来板块信息，需注意。

### 5. 财务数据限流
- 每秒最多调用100次，超过会触发流控
- 解决：`time.sleep(0.01)` 控制频率

### 6. 持久化（交易重启后保持状态）
- 使用 `pickle` 模块将全局变量 `g` 中可序列化对象保存到文件
- `__` 双下划线开头的变量不会被持久化
- 参考文档第12页示例

### 7. 交易时间段防重复
- 服务器重启时 `initialize` 和 `before_trading_start` 会被重复调用
- 使用 `set_parameters(not_restart_trade='1')` 避免重复委托

---

## 十五、API 速查表

### 下单

| 函数 | 签名 | 场景 |
|------|------|------|
| `order` | `(security, amount, limit_price=None)` | 回测/交易 |
| `order_target` | `(security, amount)` | 回测/交易 |
| `order_value` | `(security, value)` | 回测/交易 |
| `order_target_value` | `(security, value)` | 回测/交易 |
| `order_market` | `(security, amount, limit_price=None)` | 交易 |
| `order_tick` | `(security, amount, direction)` | 交易 |
| `cancel_order` | `(order_id)` | 回测/交易 |
| `cancel_order_ex` | `(entrust_no)` | 交易 |

### 行情

| 函数 | 说明 | 场景 |
|------|------|------|
| `get_history` | 最近N条K线 | 回测/交易/研究 |
| `get_price` | 范围K线数据 | 回测/交易/研究 |
| `get_snapshot` | 实时快照 | 交易 |
| `get_gear_price` | 五档行情 | 交易 |
| `get_individual_entrust` | 逐笔委托（需L2） | 交易 |
| `get_individual_transaction` | 逐笔成交（需L2） | 交易 |

### 查询

| 函数 | 说明 |
|------|------|
| `get_position(security)` | 单只持仓（Position对象） |
| `get_positions(security)` | 多只持仓（dict） |
| `get_all_positions()` | 全账户持仓（list） |
| `get_stock_name(stocks)` | 证券名称 |
| `get_stock_info(stocks, field)` | 证券基础信息 |
| `get_stock_status(stocks, query_type)` | ST/停牌/退市 |
| `get_index_stocks(code, date)` | 指数成分股 |
| `get_industry_stocks(code)` | 行业成分股 |
| `get_fundamentals(sec, table, ...)` | 财务数据 |
| `check_limit(security)` | 是否涨跌停 |

### 融资融券

| 函数 | 说明 |
|------|------|
| `margin_trade(security, amount)` | 担保品买卖 |
| `margincash_open/close` | 融资买入/卖券还款 |
| `marginsec_open/close` | 融券卖出/买券还券 |

### 期货

| 函数 | 说明 |
|------|------|
| `buy_open` / `sell_close` | 买入开仓 / 卖出平仓 |
| `sell_open` / `buy_close` | 卖出开仓 / 买入平仓 |
| `get_instruments(security)` | 合约信息 |
| `get_dominant_contract(code)` | 主力合约 |

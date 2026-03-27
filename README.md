# PTrade 量化编程 Skill

基于 PTrade 新版系统（2024/10/24）API 帮助文档构建的量化交易编程技能库，覆盖策略框架、行情获取、交易下单、持仓查询、融资融券、期货、技术指标等完整 API。

## 文件结构

```
skills/ptrade-programming/SKILL.md  # 完整的 PTrade API Skill 文档
```

## 主要内容

- **策略框架**: initialize / handle_data / before_trading_start / after_trading_end / tick_data
- **设置函数**: set_universe / set_commission / set_slippage / set_parameters 等
- **行情数据**: get_history / get_price / get_snapshot / 五档行情 / 逐笔数据
- **交易函数**: order / order_target / order_market / order_tick / cancel_order
- **持仓查询**: get_position / context.portfolio
- **融资融券**: margin_trade / margincash_open / marginsec_open
- **期货**: buy_open / sell_close / get_margin_rate
- **技术指标**: MACD / KDJ / RSI / CCI
- **实用策略模板**: 双均线、定时买、选股轮动、可转债低溢价

## 使用方式

在 OpenClaw / QClaw 中，当涉及 PTrade 量化策略编写时，系统会自动调用此 Skill。

## 来源

PTrade 新版系统 API 帮助文档 (2024/10/24)，百果论坛 www.100apple.net

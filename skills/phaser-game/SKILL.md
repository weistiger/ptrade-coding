---
name: phaser-game
description: |
  用 Phaser 3 快速创建 HTML5 2D 游戏。支持单文件小游戏和完整项目模板。
  当用户说"做个游戏"、"写个小游戏"、"HTML5游戏"、"2D游戏"、"网页游戏"、
  "用Phaser"、"game prototype"、"小游戏"时使用此技能。
  也可用于教学示例、游戏原型验证、代码沙盒演示。
---

# Phaser Game

基于 Phaser 3 的 HTML5 2D 游戏快速创建工具。

## 前置条件

- Node.js ≥ 16
- 无需额外安装：CDN 模式零依赖；项目模式使用内置脚本一键初始化

## 模式选择

| 模式 | 适用场景 | 输出 |
|------|---------|------|
| **单文件模式** | 简单小游戏、演示、原型 | 一个 `game.html` 文件 |
| **项目模式** | 正式开发、需要构建/热更新 | 完整项目目录 |

默认使用单文件模式。用户要求"正式项目"或"项目模板"时用项目模式。

---

## 单文件模式

直接生成一个自包含的 HTML 文件，Phaser 通过 CDN 加载：

```bash
python scripts/create_game.py --output <path> --name <game-name> [--type platformer|shooter|puzzle|arcade|rpg|custom] [--width 800] [--height 600]
```

脚本生成 `game.html`，双击即可在浏览器运行。

### 游戏类型说明

| --type | 说明 | 内置模板 |
|--------|------|---------|
| `platformer` | 平台跳跃 | 玩家移动/跳跃、重力、平台碰撞、收集物 |
| `shooter` | 射击 | 玩家瞄准射击、敌人波次、计分 |
| `puzzle` | 益智 | 网格/拼图/匹配类 |
| `arcade` | 街机 | 经典街机风格、分数/生命 |
| `rpg` | 角色扮演 | 场景切换、对话、角色属性 |
| `custom` | 自定义 | 空白模板，最小启动代码 |

**用户未指定类型时默认 `platformer`。**

---

## 项目模式

```bash
python scripts/create_project.py --output <path> --name <game-name>
```

生成 Vite + Phaser 项目，支持热更新、模块化开发。

初始化后：
```bash
cd <path>
npm install
npm run dev    # 开发服务器 + 热更新
npm run build  # 构建生产版本
```

---

## 开发工作流

### 1. 创建游戏

根据用户描述确定游戏类型，选择合适的模板生成代码。

### 2. 自定义开发

Phaser 3 核心概念（简明版）：

- **Scene** — 游戏场景，每个场景有 `preload()`、`create()`、`update()` 三个生命周期
- **GameObject** — 精灵（Sprite）、文字（Text）、图形（Graphics）等
- **Physics** — Arcade 物理引擎（重力、碰撞、速度）
- **Input** — 键盘、鼠标、触摸输入
- **Tween** — 补间动画（移动、缩放、淡入淡出）

常用代码片段：

```js
// 加载资源
preload() {
  this.load.image('player', 'assets/player.png');
}

// 创建精灵
create() {
  this.player = this.physics.add.sprite(100, 450, 'player');
  this.player.setCollideWorldBounds(true);
  this.player.setBounce(0.1);
  this.physics.add.gravity(800);
}

// 持续更新
update() {
  if (this.cursors.left.isDown) this.player.setVelocityX(-200);
  if (this.cursors.right.isDown) this.player.setVelocityX(200);
}

// 碰撞检测
this.physics.add.collider(this.player, this.platforms);
this.physics.add.overlap(this.player, this.stars, collectStar, null, this);
```

### 3. 无图片资源的处理

单文件模式下使用程序生成图形（Programmatic Graphics）代替外部图片：

```js
// 用 Graphics API 绘制
create() {
  const g = this.add.graphics();
  g.fillStyleStyle(0xff0000, 1);
  g.fillRect(0, 0, 32, 32);
  g.generateTexture('player', 32, 32);
  g.destroy();
}
```

这样无需任何外部资源文件即可运行。

### 4. 添加粒子效果

```js
// 简单粒子
const particles = this.add.particles(0, 0, 'particle', {
  speed: 100,
  scale: { start: 1, end: 0 },
  lifespan: 800,
  quantity: 3,
  emitting: false
});
particles.explode(20, x, y);
```

### 5. 音效

单文件模式可用 Web Audio API 生成简单音效，或使用 base64 内嵌音频：

```js
// 程序生成 beep 音效
playBeep(freq = 440, duration = 100) {
  const ctx = new (window.AudioContext || window.webkitAudioContext)();
  const osc = ctx.createOscillator();
  const gain = ctx.createGain();
  osc.connect(gain);
  gain.connect(ctx.destination);
  osc.frequency.value = freq;
  gain.gain.setValueAtTime(0.3, ctx.currentTime);
  gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + duration / 1000);
  osc.start(ctx.currentTime);
  osc.stop(ctx.currentTime + duration / 1000);
}
```

---

## 注意事项

- 单文件 HTML 双击打开即可运行，无需服务器
- 项目模式需要 `npm install` 后才能运行
- Phaser 3 CDN 版本固定为 3.80.1（稳定版），如需更新修改 `create_game.py` 中的版本号
- 所有游戏代码中用户可见的文字用中文（除非用户另有要求）
- 善用程序生成图形避免外部资源依赖

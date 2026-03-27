#!/usr/bin/env python3
"""
Phaser 3 单文件游戏生成器

用法:
    python create_game.py --output ./game.html --name "我的游戏" --type platformer
    python create_game.py -o ./game.html -n "打砖块" -t arcade --width 800 --height 600
"""

import argparse
import os
from pathlib import Path

PHASER_VERSION = "3.80.1"

TEMPLATE_BASE = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{game_name}</title>
  <style>
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{
      display: flex;
      justify-content: center;
      align-items: center;
      min-height: 100vh;
      background: #1a1a2e;
      font-family: system-ui, sans-serif;
    }}
    #game-container {{
      border-radius: 8px;
      overflow: hidden;
      box-shadow: 0 10px 40px rgba(0,0,0,0.5);
    }}
  </style>
</head>
<body>
  <div id="game-container"></div>
  <script src="https://cdn.jsdelivr.net/npm/phaser@{phaser_version}/dist/phaser.min.js"></script>
  <script>
{game_code}
  </script>
</body>
</html>
'''

# ============================================================
# 平台跳跃模板
# ============================================================
PLATFORMER_CODE = r"""
const W = {width}, H = {height};
const config = {
  type: Phaser.AUTO, width: W, height: H,
  parent: 'game-container',
  physics: { default: 'arcade', arcade: { gravity: { y: 800 }, debug: false } },
  scene: { preload, create, update }
};
const game = new Phaser.Game(config);

let player, cursors, platforms, stars, score = 0, scoreText, jumpCount = 0;

function preload() {
  const g = this.make.graphics({ x: 0, y: 0, add: false });
  g.fillStyle(0x4fc3f7); g.fillRoundedRect(0, 0, 32, 48, 8);
  g.generateTexture('player', 32, 48);
  g.clear(); g.fillStyle(0x66bb6a); g.fillRect(0, 0, 400, 24);
  g.generateTexture('platform', 400, 24);
  g.clear(); g.fillStyle(0xffd54f); g.fillStar(16, 16, 5, 16, 8);
  g.generateTexture('star', 32, 32);
  g.clear(); g.fillStyle(0xef5350); g.fillTriangle(16, 0, 0, 32, 32, 32);
  g.generateTexture('spike', 32, 32);
  g.destroy();
}

function create() {
  this.cameras.main.setBackgroundColor('#1a1a2e');
  platforms = this.physics.add.staticGroup();
  for (let i = 0; i < Math.ceil(W / 380) + 1; i++)
    platforms.create(200 + i * 380, H - 16, 'platform');
  platforms.create(600, 400, 'platform').setScale(0.5).refreshBody();
  platforms.create(150, 300, 'platform').setScale(0.4).refreshBody();
  platforms.create(750, 250, 'platform').setScale(0.3).refreshBody();
  platforms.create(400, 180, 'platform').setScale(0.35).refreshBody();

  player = this.physics.add.sprite(100, H - 100, 'player');
  player.setCollideWorldBounds(true).setBounce(0.1);

  stars = this.physics.add.group();
  [[150,260],[600,360],[750,210],[400,140],[100,H-100],[300,H-100]].forEach(([x,y]) => {
    stars.create(x, y, 'star').setBounceY(Phaser.Math.FloatBetween(0.4, 0.8));
  });

  const spikes = this.physics.add.group();
  [300, 500].forEach(x => {
    const s = spikes.create(x, H - 48, 'spike');
    s.body.allowGravity = false; s.setImmovable(true);
  });

  this.physics.add.collider(player, platforms);
  this.physics.add.collider(stars, platforms);
  this.physics.add.overlap(player, stars, (p, s) => {
    s.disableBody(true, true);
    score += 10; scoreText.setText('分数: ' + score);
    beep(880, 80);
    if (stars.countActive(true) === 0)
      stars.children.iterate(s => s.enableBody(true, s.x, 0, true, true));
  });
  this.physics.add.overlap(player, spikes, () => {
    this.physics.pause(); player.setTint(0xff0000); beep(200, 300);
    this.add.text(W/2, H/2, '游戏结束！点击重开', {
      fontSize:'32px', fill:'#fff', backgroundColor:'#000', padding:{x:20,y:10}
    }).setOrigin(0.5);
    this.input.on('pointerdown', () => location.reload());
  });

  cursors = this.input.keyboard.createCursorKeys();
  this.spaceKey = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);
  scoreText = this.add.text(16, 16, '分数: 0', { fontSize:'24px', fill:'#fff' });
  this.add.text(W/2, 30, '方向键移动，空格/↑ 跳跃（支持二段跳）', { fontSize:'14px', fill:'#666' }).setOrigin(0.5);
}

function update() {
  if (this.physics.world.isPaused) return;
  if (cursors.left.isDown) player.setVelocityX(-220);
  else if (cursors.right.isDown) player.setVelocityX(220);
  else player.setVelocityX(0);

  if (player.body.touching.down) jumpCount = 0;
  const jumpPressed = Phaser.Input.Keyboard.JustDown(cursors.up) || Phaser.Input.Keyboard.JustDown(this.spaceKey);
  if (jumpPressed && jumpCount < 2) { player.setVelocityY(-420); jumpCount++; beep(660, 60); }
}

function beep(f, d) {
  try {
    const ctx = new (window.AudioContext||window.webkitAudioContext)();
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.connect(g); g.connect(ctx.destination);
    o.frequency.value = f;
    g.gain.setValueAtTime(0.15, ctx.currentTime);
    g.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + d/1000);
    o.start(); o.stop(ctx.currentTime + d/1000);
  } catch(e) {}
}
"""

# ============================================================
# 射击模板
# ============================================================
SHOOTER_CODE = r"""
const W = {width}, H = {height};
const config = {
  type: Phaser.AUTO, width: W, height: H,
  parent: 'game-container',
  physics: { default: 'arcade', arcade: { debug: false } },
  scene: { preload, create, update }
};
const game = new Phaser.Game(config);

let player, bullets, enemies, score = 0, scoreText, lastFired = 0;

function preload() {
  const g = this.make.graphics({ x: 0, y: 0, add: false });
  g.fillStyle(0x4fc3f7); g.fillTriangle(24, 0, 0, 48, 48, 48);
  g.generateTexture('player', 48, 48);
  g.clear(); g.fillStyle(0xffeb3b); g.fillRect(0, 0, 6, 16);
  g.generateTexture('bullet', 6, 16);
  g.clear(); g.fillStyle(0xef5350); g.fillTriangle(24, 48, 0, 0, 48, 0);
  g.generateTexture('enemy', 48, 48);
  g.clear(); g.fillStyle(0xffffff); g.fillCircle(4, 4, 4);
  g.generateTexture('dot', 8, 8);
  g.destroy();
}

function create() {
  this.cameras.main.setBackgroundColor('#0d0d1a');
  for (let i = 0; i < 120; i++)
    this.add.circle(Phaser.Math.Between(0,W), Phaser.Math.Between(0,H),
      Phaser.Math.Between(1,2), 0xffffff, Phaser.Math.FloatBetween(0.2,1));

  player = this.physics.add.sprite(W/2, H - 60, 'player');
  player.setCollideWorldBounds(true);

  bullets = this.physics.add.group({ maxSize: 30 });
  enemies = this.physics.add.group();

  this.time.addEvent({ delay: 1200, callback: () => {
    const e = enemies.create(Phaser.Math.Between(48, W-48), -48, 'enemy');
    e.setVelocityY(Phaser.Math.Between(100, 220));
    e.setVelocityX(Phaser.Math.Between(-60, 60));
  }, loop: true });

  this.physics.add.overlap(bullets, enemies, (b, e) => {
    b.setActive(false).setVisible(false);
    const p = this.add.particles(e.x, e.y, 'dot', {
      speed:{min:60,max:160}, scale:{start:1,end:0}, lifespan:300, quantity:12
    });
    this.time.delayedCall(300, () => p.destroy());
    e.destroy(); score += 100; scoreText.setText('分数: ' + score);
    beep(440, 80);
  });
  this.physics.add.overlap(player, enemies, () => {
    this.physics.pause(); player.setTint(0xff0000); beep(150, 400);
    this.add.text(W/2, H/2, '游戏结束！点击重开', {
      fontSize:'32px', fill:'#fff', backgroundColor:'#000', padding:{x:20,y:10}
    }).setOrigin(0.5);
    this.input.on('pointerdown', () => location.reload());
  });

  this.cursors = this.input.keyboard.createCursorKeys();
  ['W','A','S','D'].forEach(k => this[`key${k}`] = this.input.keyboard.addKey(k));
  this.input.on('pointerdown', () => fire(this));

  scoreText = this.add.text(16, 16, '分数: 0', { fontSize:'22px', fill:'#fff' });
  this.add.text(W/2, 20, 'WASD/方向键移动，点击射击', { fontSize:'14px', fill:'#555' }).setOrigin(0.5);
}

function fire(scene) {
  if (scene.time.now - lastFired < 140) return;
  lastFired = scene.time.now;
  const b = bullets.get(player.x, player.y - 24);
  if (b) { b.setActive(true).setVisible(true).setVelocityY(-650); beep(880, 40); }
}

function update() {
  if (this.physics.world.isPaused) return;
  const spd = 380;
  player.setVelocityX((this.cursors.left.isDown||this.keyA.isDown)?-spd:(this.cursors.right.isDown||this.keyD.isDown)?spd:0);
  player.setVelocityY((this.cursors.up.isDown||this.keyW.isDown)?-spd:(this.cursors.down.isDown||this.keyS.isDown)?spd:0);
  bullets.children.iterate(b => { if (b?.active && b.y < -20) b.setActive(false).setVisible(false); });
  enemies.children.iterate(e => { if (e?.active && e.y > H + 60) e.destroy(); });
}

function beep(f, d) {
  try {
    const ctx = new (window.AudioContext||window.webkitAudioContext)();
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.connect(g); g.connect(ctx.destination);
    o.frequency.value = f;
    g.gain.setValueAtTime(0.12, ctx.currentTime);
    g.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + d/1000);
    o.start(); o.stop(ctx.currentTime + d/1000);
  } catch(e) {}
}
"""

# ============================================================
# 打砖块模板（arcade）
# ============================================================
ARCADE_CODE = r"""
const W = {width}, H = {height};
const config = {
  type: Phaser.AUTO, width: W, height: H,
  parent: 'game-container',
  physics: { default: 'arcade', arcade: { debug: false } },
  scene: { preload, create, update }
};
const game = new Phaser.Game(config);

let paddle, ball, bricks, score = 0, lives = 3, scoreText, livesText, started = false;

function preload() {
  const g = this.make.graphics({ x: 0, y: 0, add: false });
  g.fillStyle(0x4fc3f7); g.fillRoundedRect(0, 0, 100, 16, 4);
  g.generateTexture('paddle', 100, 16);
  g.clear(); g.fillStyle(0xffffff); g.fillCircle(8, 8, 8);
  g.generateTexture('ball', 16, 16);
  [0xf44336,0xff9800,0xffeb3b,0x4caf50,0x2196f3].forEach((c,i) => {
    g.clear(); g.fillStyle(c); g.fillRoundedRect(0,0,60,20,3);
    g.generateTexture('brick'+i, 60, 20);
  });
  g.destroy();
}

function create() {
  this.cameras.main.setBackgroundColor('#1a1a2e');
  paddle = this.physics.add.sprite(W/2, H-40, 'paddle').setCollideWorldBounds(true).setImmovable(true);
  ball = this.physics.add.sprite(W/2, H-60, 'ball').setCollideWorldBounds(true).setBounce(1);

  bricks = this.physics.add.staticGroup();
  const cols = Math.floor((W-40)/70), sx = (W - cols*70)/2 + 35;
  for (let r = 0; r < 5; r++)
    for (let c = 0; c < cols; c++)
      bricks.create(sx + c*70, 100 + r*30, 'brick'+r);

  this.physics.add.collider(ball, paddle, () => {
    ball.setVelocityX(10*(ball.x - paddle.x)); beep(440, 50);
  });
  this.physics.add.collider(ball, bricks, (b, brick) => {
    brick.disableBody(true, true); score += 10; scoreText.setText('分数: '+score); beep(660, 50);
    if (!bricks.countActive()) {
      this.physics.pause();
      this.add.text(W/2, H/2, '🎉 恭喜通关！', {fontSize:'36px',fill:'#4caf50',backgroundColor:'#000',padding:{x:20,y:10}}).setOrigin(0.5);
    }
  });

  this.input.on('pointermove', p => { paddle.x = Phaser.Math.Clamp(p.x, 50, W-50); if (!started) ball.x = paddle.x; });
  this.input.on('pointerdown', () => { if (!started) { started=true; ball.setVelocity(Phaser.Math.Between(-200,200), -420); } });

  scoreText = this.add.text(16, 16, '分数: 0', {fontSize:'20px',fill:'#fff'});
  livesText = this.add.text(W-16, 16, '❤❤❤', {fontSize:'20px',fill:'#f44336'}).setOrigin(1,0);
  this.add.text(W/2, 55, '点击开始，移动鼠标控制挡板', {fontSize:'14px',fill:'#666'}).setOrigin(0.5);
}

function update() {
  if (started && ball.y > H+10) {
    lives--; livesText.setText('❤'.repeat(Math.max(0,lives)));
    if (lives <= 0) {
      this.physics.pause();
      this.add.text(W/2, H/2, '游戏结束！点击重开', {fontSize:'28px',fill:'#fff',backgroundColor:'#000',padding:{x:20,y:10}}).setOrigin(0.5);
      this.input.on('pointerdown', () => location.reload());
    } else { started=false; ball.setPosition(paddle.x, H-60).setVelocity(0,0); beep(220,200); }
  }
}

function beep(f, d) {
  try {
    const ctx = new (window.AudioContext||window.webkitAudioContext)();
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.connect(g); g.connect(ctx.destination); o.frequency.value = f;
    g.gain.setValueAtTime(0.12, ctx.currentTime);
    g.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + d/1000);
    o.start(); o.stop(ctx.currentTime + d/1000);
  } catch(e) {}
}
"""

# ============================================================
# 三消益智模板
# ============================================================
PUZZLE_CODE = r"""
const W = {width}, H = {height};
const COLS = 8, ROWS = 8, TS = Math.min(Math.floor((Math.min(W,H)-100)/8), 56);
const GX = (W - COLS*TS)/2, GY = 70;
const COLORS = [0xf44336,0x2196f3,0x4caf50,0xffeb3b,0x9c27b0,0xff9800];

const config = {
  type: Phaser.AUTO, width: W, height: H,
  parent: 'game-container',
  scene: { preload, create, update }
};
const game = new Phaser.Game(config);

let grid = [], selected = null, score = 0, scoreText, busy = false;

function preload() {}

function create() {
  this.cameras.main.setBackgroundColor('#1a1a2e');
  const bg = this.add.graphics();
  bg.fillStyle(0x2a2a4e); bg.fillRoundedRect(GX-8, GY-8, COLS*TS+16, ROWS*TS+16, 8);

  initGrid(this);

  scoreText = this.add.text(W/2, 28, '分数: 0', {fontSize:'26px',fill:'#fff'}).setOrigin(0.5);
  this.add.text(W/2, H-22, '点击相邻方块交换，三个以上消除', {fontSize:'13px',fill:'#666'}).setOrigin(0.5);
}

function initGrid(scene) {
  grid = [];
  for (let r = 0; r < ROWS; r++) {
    grid[r] = [];
    for (let c = 0; c < COLS; c++) {
      let ci;
      do { ci = Phaser.Math.Between(0, COLORS.length-1); } while (wouldMatch(r,c,ci));
      grid[r][c] = { ci, tile: makeTile(scene, r, c, ci) };
    }
  }
}

function wouldMatch(r, c, ci) {
  if (c>=2 && grid[r][c-1]?.ci===ci && grid[r][c-2]?.ci===ci) return true;
  if (r>=2 && grid[r-1]?.[c]?.ci===ci && grid[r-2]?.[c]?.ci===ci) return true;
  return false;
}

function makeTile(scene, r, c, ci) {
  const x = GX + c*TS + TS/2, y = GY + r*TS + TS/2;
  const t = scene.add.circle(x, y, TS/2-3, COLORS[ci]).setInteractive();
  t.on('pointerdown', () => { if (!busy) onClick(scene, r, c); });
  return t;
}

function onClick(scene, r, c) {
  if (!selected) {
    selected = {r,c}; grid[r][c].tile.setScale(1.2); beep(440,50);
  } else {
    grid[selected.r][selected.c].tile.setScale(1);
    const dr=Math.abs(selected.r-r), dc=Math.abs(selected.c-c);
    if ((dr===1&&dc===0)||(dr===0&&dc===1)) doSwap(scene, selected.r, selected.c, r, c);
    selected = null;
  }
}

async function doSwap(scene, r1,c1,r2,c2) {
  busy = true;
  const t1=grid[r1][c1].tile, t2=grid[r2][c2].tile;
  await tween(scene, t1, {x:t2.x,y:t2.y}, 140);
  scene.tweens.add({targets:t2, x:t1.x, y:t1.y, duration:140});
  await wait(140);
  [grid[r1][c1], grid[r2][c2]] = [grid[r2][c2], grid[r1][c1]];

  const m = findMatches();
  if (m.length) { beep(660,100); await clearMatches(scene, m); }
  else {
    await tween(scene, t1, {x:t2.x,y:t2.y}, 120);
    scene.tweens.add({targets:t2, x:t1.x, y:t1.y, duration:120});
    await wait(120);
    [grid[r1][c1], grid[r2][c2]] = [grid[r2][c2], grid[r1][c1]];
    beep(220,100);
  }
  busy = false;
}

function findMatches() {
  const s = new Set();
  for (let r=0;r<ROWS;r++) for (let c=0;c<COLS-2;c++) {
    const ci=grid[r][c].ci;
    if (ci===grid[r][c+1].ci&&ci===grid[r][c+2].ci) [c,c+1,c+2].forEach(x=>s.add(r+','+x));
  }
  for (let r=0;r<ROWS-2;r++) for (let c=0;c<COLS;c++) {
    const ci=grid[r][c].ci;
    if (ci===grid[r+1][c].ci&&ci===grid[r+2][c].ci) [r,r+1,r+2].forEach(x=>s.add(x+','+c));
  }
  return [...s].map(s=>s.split(',').map(Number));
}

async function clearMatches(scene, matches) {
  score += matches.length*10; scoreText.setText('分数: '+score);
  matches.forEach(([r,c]) => scene.tweens.add({targets:grid[r][c].tile, scale:0, alpha:0, duration:180}));
  await wait(200);
  matches.forEach(([r,c]) => { grid[r][c].tile.destroy(); grid[r][c] = {ci:-1, tile:null}; });
  await dropAndFill(scene);
  const m2 = findMatches();
  if (m2.length) { beep(880,100); await clearMatches(scene, m2); }
}

async function dropAndFill(scene) {
  for (let c=0;c<COLS;c++) {
    let empty=0;
    for (let r=ROWS-1;r>=0;r--) {
      if (grid[r][c].ci===-1) { empty++; }
      else if (empty>0) {
        const nr=r+empty;
        grid[nr][c]=grid[r][c]; grid[r][c]={ci:-1,tile:null};
        scene.tweens.add({targets:grid[nr][c].tile, y:GY+nr*TS+TS/2, duration:150});
      }
    }
    for (let i=0;i<empty;i++) {
      const ci=Phaser.Math.Between(0,COLORS.length-1);
      const t=makeTile(scene,i,c,ci); t.setScale(0);
      scene.tweens.add({targets:t, scale:1, duration:150, delay:i*40});
      grid[i][c]={ci,tile:t};
    }
  }
  await wait(220);
}

function tween(scene, target, props, dur) {
  return new Promise(res => scene.tweens.add({targets:target, ...props, duration:dur, onComplete:res}));
}
function wait(ms) { return new Promise(r=>setTimeout(r,ms)); }
function update() {}

function beep(f, d) {
  try {
    const ctx=new(window.AudioContext||window.webkitAudioContext)();
    const o=ctx.createOscillator(),g=ctx.createGain();
    o.connect(g);g.connect(ctx.destination);o.frequency.value=f;
    g.gain.setValueAtTime(0.12,ctx.currentTime);
    g.gain.exponentialRampToValueAtTime(0.001,ctx.currentTime+d/1000);
    o.start();o.stop(ctx.currentTime+d/1000);
  } catch(e){}
}
"""

# ============================================================
# 空白自定义模板
# ============================================================
CUSTOM_CODE = r"""
const W = {width}, H = {height};
const config = {
  type: Phaser.AUTO,
  width: W,
  height: H,
  parent: 'game-container',
  physics: {
    default: 'arcade',
    arcade: { gravity: { y: 0 }, debug: false }
  },
  scene: { preload, create, update }
};
const game = new Phaser.Game(config);

function preload() {
  // 在这里加载资源
  // this.load.image('key', 'path/to/image.png');
}

function create() {
  this.cameras.main.setBackgroundColor('#1a1a2e');

  // 在这里创建游戏对象
  this.add.text(W/2, H/2, '{game_name}', {
    fontSize: '48px',
    fill: '#4fc3f7',
    fontStyle: 'bold'
  }).setOrigin(0.5);

  this.add.text(W/2, H/2 + 60, '开始开发你的游戏吧！', {
    fontSize: '20px',
    fill: '#888'
  }).setOrigin(0.5);
}

function update() {
  // 每帧更新逻辑
}
"""

TEMPLATES = {
    'platformer': PLATFORMER_CODE,
    'shooter': SHOOTER_CODE,
    'arcade': ARCADE_CODE,
    'puzzle': PUZZLE_CODE,
    'custom': CUSTOM_CODE,
}


def generate_game(game_name: str, game_type: str, width: int, height: int) -> str:
    """生成游戏 HTML 内容"""
    template = TEMPLATES.get(game_type, CUSTOM_CODE)
    game_code = template.replace('{width}', str(width)) \
                        .replace('{height}', str(height)) \
                        .replace('{game_name}', game_name)

    html = TEMPLATE_BASE.format(
        game_name=game_name,
        phaser_version=PHASER_VERSION,
        game_code=game_code
    )
    return html


def main():
    parser = argparse.ArgumentParser(description='Phaser 3 单文件游戏生成器')
    parser.add_argument('-o', '--output', required=True, help='输出文件路径（如 ./game.html）')
    parser.add_argument('-n', '--name', default='我的游戏', help='游戏名称')
    parser.add_argument('-t', '--type', default='platformer',
                        choices=list(TEMPLATES.keys()),
                        help='游戏类型: platformer|shooter|arcade|puzzle|custom')
    parser.add_argument('--width', type=int, default=800, help='游戏宽度（默认800）')
    parser.add_argument('--height', type=int, default=600, help='游戏高度（默认600）')
    args = parser.parse_args()

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    html = generate_game(args.name, args.type, args.width, args.height)
    output_path.write_text(html, encoding='utf-8')

    print(f'[OK] 游戏已生成: {output_path.resolve()}')
    print(f'     名称: {args.name}')
    print(f'     类型: {args.type}')
    print(f'     尺寸: {args.width}x{args.height}')
    print(f'     Phaser: v{PHASER_VERSION}')
    print(f'\n直接用浏览器打开 {output_path.name} 即可运行！')


if __name__ == '__main__':
    main()

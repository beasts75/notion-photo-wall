# notion照片墙

一个可以嵌入 Notion 的自动轮播照片墙：自动播放、淡入淡出、自动适应嵌入框大小，手机上也能左右滑动。

**嵌入链接：** https://beasts75.github.io/notion-photo-wall/

## 怎么加照片（最简单的方法）

1. 打开仓库里的 **photos** 文件夹。
2. 点右上角 **Add file → Upload files**。
3. 把照片拖进去，点下面绿色的 **Commit changes**。
4. 等 1～2 分钟，刷新 Notion 页面就能看到新照片了。

不用改任何代码，也不用维护清单，照片墙会自动读取 photos 文件夹里的所有图片。
支持 jpg、png、gif、webp。照片按文件名排序播放，想控制顺序可以在文件名前加数字，比如 `01-海边.jpg`、`02-生日.jpg`。

> 小提示：手机拍的原图通常有好几 MB，建议先压缩到 1～2 MB 以内（微信发给自己再保存就会自动压缩），加载更快。

**删除照片：** 在 photos 文件夹里点开那张照片，点右上角 `…` → **Delete file** → **Commit changes**。

## 怎么放进 Notion

在 Notion 页面里输入 `/embed`，粘贴上面的嵌入链接，然后拖动边角调整大小。

## 可选设置

在链接后面加参数就能改效果，比如：

| 想要的效果 | 链接写法 |
|---|---|
| 每张停留 8 秒（默认 5 秒） | `.../notion-photo-wall/?interval=8` |
| 铺满整个框（会裁掉边缘） | `.../notion-photo-wall/?fit=cover` |
| 随机顺序 | `.../notion-photo-wall/?order=random` |
| 米色背景（默认透明） | `.../notion-photo-wall/?bg=solid` |
| 直角（默认圆角） | `.../notion-photo-wall/?radius=0` |

多个参数用 `&` 连起来，比如 `?interval=8&order=random`。

## 注意

这个网页是公开的，知道链接的人都能看到里面的照片。

## 小盆栽（plant/）

链接：`https://beasts75.github.io/notion-photo-wall/plant/?v=1`

每条留言长一片叶子：40 条起有花苞，80 条起开花，200 条起结小牛油果。GitHub 每小时用 Notion 密钥数一次「🥑 留言箱」的留言，把数字写进 `plant/count.json`，网页只读这个数字，所以密钥不会公开。

- 不要下面那行小字：`?label=0`
- 预览某个数量的样子：`?n=300`
- 想马上更新：仓库 Actions → 小盆栽 · 数留言 → Run workflow

密钥保存在仓库 Settings → Secrets and variables → Actions 里，名字叫 `NOTION_TOKEN`。

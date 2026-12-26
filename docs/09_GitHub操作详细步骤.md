# 09 GitHub 详细操作步骤（从零到拿到仓库链接）

> 适用：学号 202402140632 贺黄鑫 网安2401班，本次作业仓库推送。
> 本地工程已就绪（作者 `贺黄鑫 <3181588080@qq.com>`，工作区干净，`origin` 已配好）。
>
> **当前进度**：步骤 1、2 已完成（用户名 `hehuangxin`，Public 空仓库 `DEAI-detection-research` 已建好）。
> 接下来只需做 **步骤 3 生成 Token → 步骤 4 推送 → 步骤 5 验证 → 步骤 6 学习通**，
> 其中步骤 4 的 `git remote add origin` 已由本地配置好，可跳过。

## 步骤 0（安全，建议先做）：修改密码并开启两步验证

之前在对话里明文发过账号密码，建议立刻处理：

1. 登录 GitHub → 右上角头像 → **Settings** → 左侧 **Password and authentication**。
2. **Change password**：输入旧密码、设置一个新密码（不要再用旧密码）。
3. 同一页面 **Two-factor authentication** → 点 **Enable two-factor authentication**，
   用手机装 Authenticator App（Microsoft Authenticator / Google Authenticator / 1Password 等）扫码，
   **把 10 个恢复码抄下来存好**（丢了就进不去账号）。
4. 顺便检查 **Settings → Emails**：确认 `3181588080@qq.com` 在邮箱列表里（推送不需要，但提交记录归属需要）。

> 开启 2FA 之后，命令行登录一律用 Token 或 SSH key，密码只在网页登录时用。

## 步骤 1：确认你的 GitHub「用户名」

`git remote` 的地址里用的是**用户名，不是邮箱**。

- 登录 GitHub → 右上角头像，下拉菜单里 `@` 后面那串就是用户名（例如 `@hhx2024`）。
- 或打开 **Settings → Public profile**，看页面 URL `https://github.com/用户名`。
- 你的用户名是 `hehuangxin`，下文命令已按此填好。

> 如果还没注册：打开 https://github.com/signup ，用 `3181588080@qq.com` 注册，
> 邮箱验证后设置用户名即可。注册时的用户名以后可以在 Settings → Account → Change username 改。

## 步骤 2：新建一个空的公开仓库

1. 登录后右上角 **+** → **New repository**（或直接打开 https://github.com/new ）。
2. 按下面填：

| 字段 | 填什么 | 为什么 |
| --- | --- | --- |
| Repository name | `deai-detection-research` | 与 `CITATION.cff`、`README.md` 里的名字一致 |
| Description（可选） | `去AI味：文本AI检测与去AI特征攻防研究课程实验` | 便于老师看懂 |
| Public / Private | **Public** | 作业要求「开源仓库」 |
| Add a README file | **不勾** | 本地已有 README，勾了会 push 冲突 |
| Add .gitignore | **不勾** | 本地已有 |
| Choose a license | **不勾** | 本地已有 LICENSE（MIT） |

3. 点 **Create repository**。
4. 创建后会停在一个「Quick setup」页面，上面有一行 URL：
   `https://github.com/hehuangxin/DEAI-detection-research.git` —— 复制它，步骤 4 要用。

## 步骤 3：生成 Personal Access Token（代替密码）

GitHub 自 2021-08 起禁用 HTTPS Git 的账号密码，push 必须用 Token。推荐 Fine-grained token：

1. 右上角头像 → **Settings** → 左侧最底下 **Developer settings**
   （或直接打开 https://github.com/settings/personal-access-tokens ）。
2. **Personal access tokens → Fine-grained tokens → Generate new token**。
3. 逐项填写：

| 字段 | 填什么 |
| --- | --- |
| Token name | `deai-homework-push`；若红字提示 **Name has already been token**，换一个没用过的名字，如 `deai-push-20261226` |
| Expiration | `30 days`（`90 days` 也可以，交完作业后建议手动 Revoke） |
| Description | 可留空 |
| Resource owner | 选你自己（`hehuangxin`） |
| Repository access | **Only select repositories** → 勾 `deai-detection-research`（页面显示 `Selected 1 repository` 即正确） |
| Permissions | 点 **+ Add permissions** → 在列表里找到 **Contents** → 把它的下拉设为 **Read and write**；其余全部保持 No access |

> 名字重复的两种处理：若之前生成的 token 字符串还留着，直接拿去用即可；
> 若已丢失（GitHub 不提供二次查看），换个名字新建一个，
> 再到 Fine-grained tokens 列表把旧 token **Revoke** 掉，避免多余凭据。
>
> 若用老版 **Tokens (classic)** → Generate new token (classic)，勾 `repo` 这一项即可，
> 但权限是整个账号的全部仓库，能细粒度就别用 classic。

4. 点 **Generate token**，**立刻复制**那串 `github_pat_...`（页面关掉后就再也看不到了）。
   临时存到密码管理器或剪贴板，**不要写进任何文件、不要发给别人、不要提交进仓库**。

## 步骤 4：在自己电脑的终端推送（不是这个沙箱环境）

打开 **Git Bash** 或 PowerShell，执行：

```bash
cd "C:/Users/落寞的挫败旋律/WorkBuddy/2026-12-26-12-58-43"

# 确认状态干净、origin 已配置（应显示 https://github.com/hehuangxin/DEAI-detection-research.git）
git status --short && git remote -v

# 本地已配好 origin，下面这行仅在 remote 丢失时才需要重设：
# git remote add origin https://github.com/hehuangxin/DEAI-detection-research.git
git branch -M main          # 本地 master 改名为 main
git push -u origin main    # 首次推送并建立追踪
```

**认证弹窗怎么填**：Windows 会弹出标题为 **Connect to GitHub / GitHub Sign in** 的
Git Credential Manager 窗口，默认停在 **Browser/Device** 标签：

- **推荐**：点蓝色 **Sign in with your browser** → 浏览器跳到 GitHub 授权页（已登录则直接点
  **Authorize / Continue**，若开了 2FA 再输一次验证码）→ 自动回到终端继续 push。
  这条最省事，甚至可以不生成 Token。
- **用 Token**：点右上角 **Token** 标签 → 粘贴步骤 3 的 `github_pat_...` → 确认。
- **浏览器流程卡住**：回到窗口点 **Sign in with a code**，按提示打开
  `github.com/login/device` 输入页面显示的一次性代码。
- 若弹的是纯命令行 `Username for 'https://github.com':` / `Password for ...`：
  Username 填 `hehuangxin`，Password **粘贴 Token**（不是账号密码）。

一次成功后凭据会被 Windows 凭据管理器记住，以后 `git push` 不再问。若弹的是错误凭据缓存导致
反复 `Authentication failed`，到 **控制面板 → 凭据管理器 → Windows 凭据** 删掉
`git:https://github.com` 相关条目再试；没弹凭据管理器时先执行
`git config --global credential.helper manager`。

> 备选方案 SSH key（不想用 Token 时）：
> `ssh-keygen -t ed25519 -C "3181588080@qq.com"` → 一路回车 →
> `cat ~/.ssh/id_ed25519.pub` 全选复制 → GitHub **Settings → SSH and GPG keys → New SSH key** 粘贴 →
> `git remote set-url origin git@github.com:hehuangxin/deai-detection-research.git` → `git push -u origin main`。

## 步骤 5：验证推送成功

浏览器打开 `https://github.com/hehuangxin/DEAI-detection-research` ，逐项确认：

- 仓库名旁标着 **Public**；
- 文件列表里有 `README.md`、`LICENSE`、`CITATION.cff`、`deai/`、`scripts/`、`data/`、`results/`、`charts/`、`docs/`、`tool/`；
- 点 **commits** 能看到全部提交，作者都是 `贺黄鑫`，
  点开任一提交邮箱应为 `3181588080@qq.com`；
- 点 `charts/index.html` 或 `charts/fig1_detector_auc.png` 能正常预览；
- 顶部 **Code** 标签页能看到 README 渲染内容（中文字体正常）。

终端里也可交叉验证：`git ls-remote origin` 应返回 `refs/heads/main`。

## 步骤 6：把链接交到学习通

- 复制地址栏 `https://github.com/hehuangxin/DEAI-detection-research`
- 填进学习通作业文本框/备注（模板见 `docs/08_学习通提交清单.md`）
- 附件上传根目录的 `作业提交包_202402140632_贺黄鑫.zip`

**可选收尾**：把 `CITATION.cff` 的 `repository-code` 占位换成真实地址，再同步一次：

```bash
git add CITATION.cff && git commit -m "docs: 更新仓库地址" && git push
```

（不影响学习通本次提交，可交完再做。）

## 常见报错速查

| 报错 | 原因 / 处理 |
| --- | --- |
| `remote origin already exists` | 之前加过：`git remote set-url origin https://github.com/hehuangxin/DEAI-detection-research.git` |
| `Authentication failed` / `Invalid username or password` | 密码栏粘的是账号密码 → 换成 Token；用户名填的是邮箱 → 换成 GitHub 用户名 |
| `Repository not found` | 仓库名/用户名拼错、仓库是 Private 而 Token 没授权、或 Token 只勾了别的仓库 → 回步骤 3 检查 Repository access |
| `failed to push some refs` / `! [rejected]` | 建仓库时勾了 README/license 导致远程有初始提交 → 新建空仓库重来；确实需要时用 `git pull --rebase origin main` 后再 push |
| `Permission denied (publickey)` | 用了 SSH 地址但没配 key → 换回 HTTPS 地址或按步骤 4 配 SSH key |
| `SSL certificate problem` / `Empty reply from server` / 超时 | 网络或代理问题：换网络（手机热点）、关掉代理、或改用 Gitee 镜像仓库（学习通只要求「开源仓库」，Gitee 也可） |
| 推完发现作者邮箱不对 | 本地已重写过历史，正常不会出现；若出现则 `git log -1 --format='%ae'` 检查 |

## 仍需要本人操作的边界

本环境（沙箱）无 GitHub 网络连通性、无账号凭据，也不能代替完成网页上的登录/2FA/建仓库/Token 生成。
本地工程、提交历史、提交包均已备好，按步骤 4 那三行命令即可完成推送。

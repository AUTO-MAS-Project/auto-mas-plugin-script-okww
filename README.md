<!-- auto-mas:i18n
{
  "display_name_i18n": {"de_DE":"ok-ww-Adapter","sv_SE":"ok-ww-adapter","zh_TW":"ok-ww 專項","zh_CN":"ok-ww 专项","en":"ok-ww adapter","ja":"ok-ww アダプター"},
  "description_i18n": {"de_DE":"Verwaltet ok-ww-Instanzen und -Konten in AUTO-MAS.","sv_SE":"Hantera ok-ww-instanser och -konton i AUTO-MAS.","zh_TW":"在 AUTO-MAS 中管理 ok-ww 託管與帳號。","zh_CN":"在 AUTO-MAS 中管理 ok-ww 托管与账号。","en":"Manage ok-ww instances and accounts in AUTO-MAS.","ja":"AUTO-MAS で ok-ww の実行設定とアカウントを管理します。"},
  "tags_i18n": {"de_DE":["Wuthering Waves","Skriptadapter"],"sv_SE":["Wuthering Waves","Skriptadapter"],"zh_TW":["鳴潮","腳本轉接"],"zh_CN":["鸣潮","脚本适配"],"en":["Wuthering Waves","Script adapter"],"ja":["鳴潮","スクリプト"]}
}
-->

<h1 align="center">AUTO-MAS · ok-ww 专项</h1>

<p align="center">用 ok-ww 按账号或批次运行《鸣潮》任务。</p>

<p align="center">
  <a href="https://github.com/AUTO-MAS-Project/auto-mas-plugin-script-okww/stargazers"><img alt="Stars" src="https://img.shields.io/github/stars/AUTO-MAS-Project/auto-mas-plugin-script-okww?style=flat-square"></a>
  <a href="https://github.com/AUTO-MAS-Project/auto-mas-plugin-script-okww/forks"><img alt="Forks" src="https://img.shields.io/github/forks/AUTO-MAS-Project/auto-mas-plugin-script-okww?style=flat-square"></a>
  <a href="https://github.com/AUTO-MAS-Project/auto-mas-plugin-script-okww/commits/main"><img alt="最近提交" src="https://img.shields.io/github/last-commit/AUTO-MAS-Project/auto-mas-plugin-script-okww?style=flat-square"></a>
  <a href="https://github.com/AUTO-MAS-Project/auto-mas-plugin-script-okww/graphs/contributors"><img alt="贡献人数" src="https://img.shields.io/github/contributors/AUTO-MAS-Project/auto-mas-plugin-script-okww?style=flat-square"></a>
  <a href="https://github.com/AUTO-MAS-Project/auto-mas-plugin-script-okww/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/AUTO-MAS-Project/auto-mas-plugin-script-okww/ci.yml?style=flat-square"></a>
  <a href="https://pypi.org/project/auto-mas-okww-adapter/"><img alt="PyPI" src="https://img.shields.io/pypi/v/auto-mas-okww-adapter?style=flat-square"></a>
  <a href="https://github.com/AUTO-MAS-Project/auto-mas-plugin-script-okww/blob/main/LICENSE"><img alt="许可证" src="https://img.shields.io/github/license/AUTO-MAS-Project/auto-mas-plugin-script-okww?style=flat-square"></a>
</p>

<!-- maintainers:start -->
**主要负责人**　[@jinghero](https://github.com/jinghero)
<!-- maintainers:end -->

## 功能介绍

可以为《鸣潮》的每个账号编辑原生配置、备份并恢复设置，也可以把多个账号交给 ok-ww 批量切换。升级到插件版宿主后，原有托管继续使用之前的配置。

## 首次使用

1. 在已支持插件版 ok-ww 的宿主中启用专项。仍内置该专项的宿主请继续使用内置版本。
2. 新建托管，选择现有的 ok-ww 安装目录，为账号配置任务和计划。
3. 手动运行一次并核对每个账号的结果。

选择 ok-ww 原生切号或批量切号时，默认参数会运行 `MultiAccountConfigTask`。如需自定义启动参数，请保留这个任务，以便 ok-ww 为每个账号记录结果。

## 问题反馈

遇到问题或有功能建议，请前往 [AUTO-MAS 主仓 Issues](https://github.com/AUTO-MAS-Project/AUTO-MAS/issues) 反馈。

## 参与贡献

先阅读[插件开发与调试](https://doc.auto-mas.top/developer/plugins/fundamentals/develop.html)。插件源码位于 [src](https://github.com/AUTO-MAS-Project/auto-mas-plugin-script-okww/tree/main/src)，SDK 和第三方依赖见 [pyproject.toml](https://github.com/AUTO-MAS-Project/auto-mas-plugin-script-okww/blob/main/pyproject.toml)。历次更新见[更新日志](https://github.com/AUTO-MAS-Project/auto-mas-plugin-script-okww/blob/main/CHANGELOG.md)。

<details>
<summary>开发、测试与发布说明</summary>

### 发布

CI、演练和发布按插件声明的 `auto-mas-core` 依赖匹配主仓 SDK 标签。手动运行 `publish.yml` 可在 Windows 和 Linux 上严格验收，不会上传 PyPI。

默认分支推送和拉取请求都会构建 wheel 和源码包。维护者准备发版时，更新 `pyproject.toml` 的版本和 `CHANGELOG.md`，再推送与版本一致的 `v<版本>` 标签。`publish.yml` 会校验包元数据，并通过 GitHub 的 `pypi` 环境将同一批构建产物上传至 PyPI。

</details>

## 关于

### 特别鸣谢

- 感谢 [ok-wuthering-waves](https://github.com/ok-oldking/ok-wuthering-waves) 开发者提供任务执行、批量切号和插件图标。

### 贡献者

感谢以下贡献者对本项目做出的贡献

<a href="https://github.com/AUTO-MAS-Project/auto-mas-plugin-script-okww/graphs/contributors">

  <img src="https://contrib.rocks/image?repo=AUTO-MAS-Project/auto-mas-plugin-script-okww" />

</a>

### Star History

[![仓库 Star 趋势](https://api.star-history.com/chart?repos=AUTO-MAS-Project/auto-mas-plugin-script-okww&type=date)](https://www.star-history.com/?repos=AUTO-MAS-Project/auto-mas-plugin-script-okww&type=date)

### 官方社区

欢迎加入 AUTO-MAS 项目组官方社群！

- QQ 交流群：[957750551](https://qm.qq.com/q/bd9fISNoME)
- QQ 开发者交流群：[1094208135](https://qm.qq.com/q/MJYbfjwScM)
- Telegram：[@AUTO_MAS_top](https://t.me/AUTO_MAS_top)

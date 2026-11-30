# 交互报表与本地 JSON 调试

## 正文链接

单文件报表以及 ZIP 中的入口和子页面都可以使用标准 HTML 链接。指向当前报表版本目录以外的 HTTP 或 HTTPS 链接在新标签页打开，无需设置 `target="_blank"`。ZIP 包内页面可使用相对路径跳转，页内定位使用 `#锚点`。

## 在广场确认一项数据

在报表 HTML 内放置按钮与业务脚本。阅读器在入口业务脚本运行前注入 `window.reportState`，单 HTML 和 ZIP 入口均可直接调用。能访问区块的用户可读写该期次的共享 JSON，也可通过阅读器的「编辑数据」查看、格式化、校验并保存。首次读取新期次得到空对象，单份数据上限 256 KiB。

长整型业务标识建议使用 JSON 字符串。共享数据包含 JavaScript 读写时会失真的数字时，广场内的 `reportState.read()` 返回 `STATE_NUMBER_PRECISION`，可通过「编辑数据」保留原始精度并修改。

```html
<p id="status">读取中</p><button id="confirm" disabled>确认日报</button>
<script>
  const statusText = document.querySelector('#status');
  const button = document.querySelector('#confirm');
  let snapshot;

  async function refresh() {
    snapshot = await reportState.read();
    statusText.textContent = snapshot.data?.confirmed ? '已确认' : '待确认';
    button.disabled = snapshot.data?.confirmed === true;
  }

  button.onclick = async () => {
    button.disabled = true;
    try {
      await reportState.save({ ...snapshot.data, confirmed: true }, { version: snapshot.version });
      await refresh();
    } catch (error) {
      statusText.textContent = error.message + '，请重新打开并核对最新状态';
    }
  };
  refresh().catch(error => { statusText.textContent = error.message; });
</script>
```

`read()` 返回 `{ data, version }`。保存会替换整份 JSON，示例使用对象展开保留其他字段。收到 `STATE_VERSION_CONFLICT` 时重新读取并让用户核对，避免用旧草稿覆盖他人的确认。收到 `REPORT_REVISION_CHANGED` 时重新打开新版报表。

覆盖同一期时，上传脚本可传 `--state-policy inherit` 继承上一版 JSON，或传 `--state-policy clear` 从空对象开始。省略该参数时默认继承。

## 在本地使用同一套读写方法

在本地 HTML 的业务脚本前引入目标环境的独立 SDK。推荐用桌面 Chrome 或 Edge 通过 localhost 打开。

| 环境 | 本地 HTML 中使用的完整脚本标签 |
|---|---|
| 测试 | `<script src="https://pre-zjic.zhejianglab.com/control/assets/report-state-v1.js"></script>` |
| 生产 | `<script src="https://zjic.zhejianglab.com/control/assets/report-state-v1.js"></script>` |

给页面加一个「选择本地 JSON」按钮，在其点击回调中调用 `await reportState.selectLocalFile()`。返回值与 `read()` 相同。可从内容为 `{"confirmed":false}` 的文件开始，后续 read/save 操作选中的文件。保存时按浏览器提示授予写权限，刷新后重新选择文件。上传到广场时可移除本地选文件步骤和外部脚本标签，保留业务读写代码。下载接口返回上传的原始 HTML/ZIP，平台维护的共享状态单独保存。
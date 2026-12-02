# 补丁目录（v1.8.0 起）

小修不再整包发版：把改动过的代码文件打进签名补丁，放这里，客户端下次启动自动装。**版本号不动。**

## 发一个补丁

```powershell
$py = 'F:\Harness\toolchain\python\envs\default\Scripts\python.exe'
$t  = 'F:\Harness\projects\热点新闻\repo'
# 1) 把改好的文件放进一个暂存目录（路径要与 exe 同级，例如 server.py）
& $py "$t\tools\热更原型.py" pack --app hotnews --seq <下一个序号> --src <暂存目录> `
    --files server.py --out "$t\patches" --min-launcher 1.8.0
# 2) 只提交补丁三件套（zip + patch.json + patch.sig）
git -C $t add patches; git -C $t commit -m "patch: seq <n> 修 xxx"; git -C $t push
```

## 规矩

- `seq` 必须比上一号大（客户端拒绝回滚）；**别删旧补丁**，老客户端要按序号追。
- 只放代码文件（server.py、app.py、patcher.py 这类）；配置、缓存、日志不进补丁。
- 补丁下载后**下次启动**才生效；启动后 20 秒自证健康，连着两次起不来会自动退回上一版。
- 打包用仓库外那把私钥（`F:\Harness\secrets\raw\hotnews-ed25519.key`），公钥已在客户端里（`f6931bd2…`）。
- 本地验证：`python tools\热更通道自测.py`；真机滚动验证见 `%TEMP%\hn-hotpatch-e2e` 的做法（`HOTNEWS_PATCH_BASE` 指本地 http.server）。

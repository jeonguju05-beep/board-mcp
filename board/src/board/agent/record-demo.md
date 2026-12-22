# 데모 영상 녹화 가이드 (AI 에이전트용)

서비스 쇼케이스에 등록하려는데 데모 영상이 없을 때 따르는 절차입니다.
**"영상이 없어서 등록할 수 없다"로 끝내지 마세요.** 직접 녹화하거나, 녹화 창을 띄워 사용자가 조작하게 안내하세요.

## 1. 방식 고르기

| 상황 | 방식 |
|---|---|
| 로그인 없이 주요 기능을 볼 수 있음 | **A. 자동 녹화**: 에이전트가 화면을 조작하며 녹화 |
| 로그인, 카메라·마이크, 본인 인증이 필요하거나 사용자가 직접 보여주고 싶어 함 | **B. 직접 조작 녹화**: 에이전트가 녹화되는 창을 띄우고 사용자가 조작 |
| 웹이 아니거나(모바일 앱 등), 브라우저를 실행할 수 없는 환경 | **C. 화면 녹화 안내**: 사용자가 OS 기능으로 녹화 |

- 녹화 대상은 배포 링크입니다. 배포 사이트에서 안 되면 로컬에서 실행해 녹화해도 되지만, 그 사실을 사용자에게 알리세요.
- 비밀번호를 채팅으로 받지 마세요. 로그인이 필요하면 B로 하고, 사용자가 창에 직접 입력하게 합니다.
- 실제로 동작하는 화면만 녹화합니다. 화면을 꾸며내거나 다른 서비스의 영상을 쓰지 않습니다.
- 자동 녹화에서 결제, 메일 발송, 데이터 삭제처럼 되돌리기 어려운 동작은 하지 마세요.

## 2. 준비

Node.js가 필요합니다. 서비스 저장소를 건드리지 않도록 저장소 밖의 임시 폴더에서 실행합니다.

```bash
npm init -y
npm i playwright
npx playwright install chromium
```

같은 폴더에 `record-demo.mjs`를 만듭니다.

```js
// 사용법: node record-demo.mjs <서비스 주소> [auto|manual]
import { chromium } from "playwright";
import { copyFile } from "node:fs/promises";

const [url, mode = "auto"] = process.argv.slice(2);
if (!url) throw new Error("서비스 주소를 넘기세요");
const manual = mode === "manual";
const size = { width: 1280, height: 720 };

// 자동 녹화에서 보여줄 장면. 서비스에 맞게 고쳐 쓰세요.
async function scenario(page) {
  await page.waitForTimeout(2000);
  // 예: await page.getByRole("button", { name: "시작하기" }).click();
  //     await page.getByLabel("제목").pressSequentially("첫 기록", { delay: 80 });
  await page.mouse.move(640, 400, { steps: 20 });
  for (let i = 0; i < 6; i++) {
    await page.mouse.wheel(0, 250);
    await page.waitForTimeout(700);
  }
}

const browser = await chromium.launch({ headless: !manual });
const context = await browser.newContext({
  viewport: size,
  locale: "ko-KR",
  recordVideo: { dir: "raw-video", size },
});

// 녹화에는 마우스 커서가 찍히지 않으므로 커서 위치를 점으로 표시
await context.addInitScript(() => {
  if (window !== window.top) return;
  addEventListener("DOMContentLoaded", () => {
    const dot = document.createElement("div");
    Object.assign(dot.style, {
      position: "fixed", left: "-40px", top: "-40px", width: "22px", height: "22px",
      margin: "-11px 0 0 -11px", borderRadius: "50%", background: "rgba(37,99,235,.45)",
      border: "2px solid #fff", boxShadow: "0 0 4px rgba(0,0,0,.4)",
      pointerEvents: "none", zIndex: "2147483647",
    });
    document.documentElement.append(dot);
    addEventListener("mousemove", (e) => {
      dot.style.left = e.clientX + "px";
      dot.style.top = e.clientY + "px";
    }, true);
  });
});

const page = await context.newPage();
const video = page.video();
let failed;
try {
  await page.goto(url, { waitUntil: "load", timeout: 60000 });
  if (manual) {
    console.log("녹화 중입니다. 시연이 끝나면 브라우저 창을 닫으세요.");
    if (!page.isClosed()) await page.waitForEvent("close", { timeout: 0 });
  } else {
    await scenario(page);
  }
} catch (e) {
  failed = e;
}
await context.close().catch(() => {});
const raw = await video.path();
await browser.close().catch(() => {});
if (failed) throw failed;
await copyFile(raw, "demo.webm");
console.log("저장했습니다: demo.webm");
```

## 3. 녹화

### A. 자동 녹화

1. 사이트를 먼저 열어 보고 핵심 기능 2~4개를 보여주는 장면을 정합니다. 30~90초가 적당합니다.
2. `scenario()`를 그 장면에 맞게 고칩니다. 동작 사이에 1초 안팎의 간격을 두세요.
3. `node record-demo.mjs https://내-서비스 auto`

### B. 직접 조작 녹화

1. 사용자에게 먼저 알려주세요: 곧 브라우저 창이 열리고 **열리는 순간부터 녹화**된다는 것, 보여주면 좋을 장면 2~4개, 화면의 개인정보가 그대로 찍히므로 테스트 계정을 권한다는 것, 끝나면 **창을 닫으면 저장**된다는 것.
2. 사용자가 준비됐다고 하면 실행합니다. 사용자가 끝낼 때까지 기다려야 하므로 백그라운드로 실행하세요: `node record-demo.mjs https://내-서비스 manual`
3. 처음 열린 탭만 저장됩니다. 새 탭으로 열리는 화면은 담기지 않습니다. 소리는 녹음되지 않습니다.

브라우저 창은 사용자의 컴퓨터에서만 보입니다. 원격·클라우드 환경에서 실행 중이면 C로 하세요.

### C. 화면 녹화 안내

- Windows: 캡처 도구(`Win+Shift+R`)
- macOS: `Cmd+Shift+5`
- iPhone·Android: 제어 센터 또는 빠른 설정의 화면 녹화

끝나면 파일 경로를 받거나, 사용자가 YouTube에 '일부 공개'로 올린 주소를 받으세요.

## 4. 확인

영상을 열거나 몇 장면을 캡처해서 빈 화면, 오류 화면, 로딩만 찍힌 화면이 아닌지 봅니다. 이상하면 다시 녹화하세요.
그다음 **사용자에게 파일 경로를 알려주고, 공개해도 되는지 확인받습니다.** 이름, 이메일, 금액 같은 개인정보가 보이면 짚어 주세요.

## 5. 공개 주소 만들기

게시판은 파일을 받지 않고 주소(`demo_url`)를 받습니다. 사용자가 공개에 동의한 뒤에 올리세요.

**공개 GitHub 저장소 (20MB 이하 mp4·webm)**: 에이전트가 끝까지 할 수 있는 방법입니다.

1. 영상을 서비스 저장소의 `docs/demo.webm`으로 커밋하고 푸시합니다.
2. 주소는 `https://cdn.jsdelivr.net/gh/<소유자>/<저장소>@<커밋 해시>/docs/demo.webm`입니다. 브랜치 이름 대신 커밋 해시를 쓰면 캐시 때문에 옛 영상이 나오지 않습니다.
3. `curl -sI <주소>`가 200이고 `content-type`이 `video/`로 시작하는지 확인합니다.

`raw.githubusercontent.com`이나 GitHub 릴리스 주소는 영상 형식으로 전송되지 않아 재생이 안 될 수 있으니 쓰지 마세요.

**비공개 저장소이거나 20MB가 넘을 때**: 사용자에게 YouTube(일부 공개 가능) 또는 Vimeo에 올려 달라고 하고 주소를 받습니다.

## 6. 등록으로 돌아가기

이 주소를 `demo_url`로 넣고 나머지 항목과 함께 사용자에게 보여준 뒤, 확인을 받아 등록합니다. 등록 방법: {base}/llms.txt

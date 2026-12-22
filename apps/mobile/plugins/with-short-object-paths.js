// 윈도우에서 C++ 빌드 경로가 260자를 넘어 실패하는 것을 막는다.
// CMake가 긴 오브젝트 파일 경로를 해시로 줄이게 한다 (React Native가 1024로 꺼 둔 기능).
const { withAppBuildGradle } = require('expo/config-plugins');

module.exports = (config) =>
  withAppBuildGradle(config, (c) => {
    if (!c.modResults.contents.includes('CMAKE_OBJECT_PATH_MAX')) {
      c.modResults.contents = c.modResults.contents.replace(
        /defaultConfig\s*\{/,
        `$&
        if (org.gradle.internal.os.OperatingSystem.current().isWindows()) {
            externalNativeBuild { cmake { arguments "-DCMAKE_OBJECT_PATH_MAX=250" } }
        }`,
      );
    }
    return c;
  });

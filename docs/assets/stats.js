// 방문 통계(GoatCounter, 쿠키 없음). 통계 화면: https://<CODE>.goatcounter.com
// CODE가 비어 있으면 아무것도 불러오거나 보내지 않는다.
(() => {
  const CODE = "statsmarket";
  if (!CODE) return;

  // 표의 시즌, 정렬 같은 조건은 떼고 선수 번호만 남긴다. 그러지 않으면 같은 페이지가 조건마다 따로 세어진다.
  const page = location.pathname.replace(/index\.html$/, ""), player = page.endsWith("/records/player.html");
  const id = new URLSearchParams(location.search).get("id");
  window.goatcounter = { path: player ? `${page}?id=${id}` : page };

  const count = () => {
    const s = document.createElement("script");
    s.dataset.goatcounter = `https://${CODE}.goatcounter.com/count`;
    s.async = true;
    s.crossOrigin = "anonymous";
    s.integrity = "sha384-atnOLvQb9t+jTSipvd75X2yginT4PjVbqDdlJAmxMm+wYElFmeR6EmLP5bYeoRVQ"; // count.v5.js가 바뀌면 브라우저가 실행하지 않는다
    s.src = "https://gc.zgo.at/count.v5.js";
    document.head.append(s);
  };
  // 선수 페이지는 기록을 불러온 뒤 제목에 이름이 들어간다(records.js). 그때 세어야 통계에 이름이 보인다.
  if (!player) return count();
  new MutationObserver((_, o) => { o.disconnect(); count(); }).observe(document.querySelector("title"), { childList: true });
})();

import fs from "node:fs";
const read = (f) => fs.readFileSync("dist/" + f, "utf8");
let html = read("index.html")
  .replace(
    /<link rel="stylesheet"[^>]*href="\.\/([^"]+)"[^>]*>/g,
    (_, p) => "<style>" + read(p) + "</style>",
  )
  .replace(
    /<script type="module"[^>]*src="\.\/([^"]+)"[^>]*><\/script>/g,
    (_, p) =>
      '<script type="module">' +
      read(p).replace(/<\/script/gi, "<\\/script") +
      "</script>",
  );
if (html.includes("./assets/") || !html.includes("<style>"))
  throw Error("Assets missing");
const license = fs.readFileSync("docs/NOTICE.txt","utf8").replaceAll("--","—");
fs.writeFileSync("../ViLexGraph.html", html+"\n<!--\n"+license+"\n-->");

import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
import assert from "node:assert/strict";
mkdirSync("test-results", { recursive: true });
// TEST_URL kiểm tra bản đã deploy, mặc định là tệp offline.
const url =
  process.env.TEST_URL ||
  new URL("../../ViLexGraph.html", import.meta.url).href;
const browser = await chromium.launch({
  executablePath: process.env.BROWSER_PATH || undefined,
});
try {
  const errors = [];
  const run = async ([width, height]) => {
    const page = await browser.newPage({ offline: url.startsWith("file:") });
    page.setDefaultTimeout(8000);
    page.on("pageerror", (e) => {
      errors.push(e);
      console.log(e);
    });
    page.on("request", (r) => {
      if (r.url().startsWith("http") && !r.url().startsWith(url))
        errors.push(r.url());
    });
    const button = (name) => page.getByRole("button", { name, exact: true });
    const click = (name) => button(name).first().click();
    const has = async (s) =>
      page.getByText(s, { exact: false }).first().waitFor();
    const snap = async (name, w) => {
      await page.evaluate(() => document.fonts.ready);
      const [actual, h] = await page.evaluate(() => [
        document.documentElement.scrollWidth,
        document.documentElement.scrollHeight,
      ]);
      console.log(name, w, actual, h);
      assert(actual <= w + 1);
      await page.screenshot({
        path: "test-results/" + name + "-" + w + ".png",
        fullPage: true,
      });
    };
    await page.setViewportSize({ width, height });
    await page.goto(url);
    await has("Tra cứu pháp luật theo ngày");
    await snap("home", width);
    await click("Xem câu trả lời");
    await has("07:00 – 17:00");
    await page.locator(".cite").click();
    await has("Chi tiết căn cứ");
    await snap("source", width);
    await page.keyboard.press("Escape");
    await click("So sánh theo ngày");
    await snap("compare", width);
    await page.locator("input").first().fill("2025-03-01");
    await has("Hãy chọn hai ngày");
    assert.equal(
      await page.locator("input").first().inputValue(),
      "2025-02-28",
    );
    await click("Đảo ngày");
    assert(
      (await page.locator(".hours").first().innerText()).includes("05:00"),
    );
    await page.locator("input").first().fill("2025-02-25");
    await has("Chưa có dữ liệu");
    await click("Đặt lại");
    await click("Cơ chế");
    await click("Quy trình");
    await click("Nhánh chính");
    await has("20 kết quả chính");
    await click("Lan truyền");
    await page.getByRole("switch").click();
    await has("Chỉ xét khoảng riêng");
    await click("30/06/2016");
    await has("Điều 8 vẫn còn");
    await click("Trình diễn");
    for (let i = 0; i < 6; i++) {
      await snap("step" + i, width);
      if (i === 3) {
        await page.locator(".distribution button").first().click();
        await has("722 mẫu");
        await page.locator(".distribution button").first().click();
      }
      if (i === 4) {
        await page.locator("select").selectOption("3");
        await has("257 mẫu");
        await page.locator("select").selectOption("1");
        await click("RQ1 · Lỗi");
        await has("50,8");
        await snap("rq1", width);
        await click("RQ3 · Thành phần");
        await has("28,3");
        await snap("rq3", width);
      }
      if (i !== 5) await page.keyboard.press("ArrowRight");
    }
    await click("Kết thúc");
    await click("ViLexTime");
    await click("Thư viện");
    await has("706 mẫu · 196");
    await click("Tập chính");
    await has("311 mẫu · 155");
    await page.locator(".search input").fill("tai lieu giao duc");
    const [icon, field] = await Promise.all(
      [".search svg", ".search input"].map((s) =>
        page.locator(s).boundingBox(),
      ),
    );
    assert(icon.x + icon.width <= field.x, "search icon must sit beside input");
    await snap("library", width);
    await page.locator(".item button").first().click();
    await has("Đáp án tham chiếu");
    await click("So sánh theo ngày");
    await has("đặc khu");
    await click("Chỉnh câu hỏi");
    await page.locator("textarea").fill("câu ngoài danh sách");
    await click("Xem câu trả lời");
    await has("Chưa có dữ liệu minh họa");
    await click("Lịch sử tra cứu");
    await click("Xóa lịch sử");
    await has("Chưa có lượt");
    await page.keyboard.press("Escape");
    await click("Tra cứu");
    await page.locator(".examples button").last().click();
    await click("Xem câu trả lời");
    await has("Đáp án tham chiếu");
    await click("So sánh theo ngày");
    await has("Cùng phiên bản");
  };
  await Promise.all(
    [
      [1366, 768],
      [390, 844],
      [1440, 900],
    ].map(run),
  );
  assert.deepEqual(errors, []);
  console.log("PASS");
} finally {
  await browser.close();
}

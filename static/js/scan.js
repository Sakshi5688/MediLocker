// Read the QR code in the browser, then send its text to the server.
const scanner = new Html5QrcodeScanner("reader", { fps: 10, qrbox: 250 });

scanner.render((text) => {
  document.getElementById("code").value = text;
  scanner.clear();
  document.getElementById("scan-form").submit();
});

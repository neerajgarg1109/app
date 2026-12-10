import { parseEmvTlv, parseQrMccPayload } from "./qrMccParser";
import { getMccByCode, INDIAN_MCC_CODES, searchMccCodes } from "../data/indianMccCodes";

describe("QR payload parsing", () => {
  test("extracts UPI merchant, VPA, amount, MCC and orgid", () => {
    const result = parseQrMccPayload("upi://pay?pa=merchantname123%40okaxis&pn=Local%20Store&mc=5411&am=120.50&orgid=000001");
    expect(result).toMatchObject({ type: "upi", status: "parsed", mcc: "5411", payeeName: "Local Store", amount: "120.50", orgid: "000001" });
    expect(result.payeeVpa).toBe("me***@okaxis");
  });

  test("flags absent and zero UPI MCC values", () => {
    expect(parseQrMccPayload("upi://pay?pa=person%40upi&pn=Person").status).toBe("missing-mcc");
    expect(parseQrMccPayload("upi://pay?mc=0000").status).toBe("missing-mcc");
  });

  test("reads EMV tag 52, merchant name and city", () => {
    const result = parseQrMccPayload("0002010102115204541153033565802IN5910Test Store6005Delhi6304ABCD");
    expect(result).toMatchObject({ type: "bharatqr", status: "parsed", mcc: "5411", merchant: "Test Store", city: "Delhi" });
    expect(parseEmvTlv("0002010102115204000053033565802IN5910Test Store6005Delhi6304ABCD").status).toBe("missing-mcc");
  });

  test("identifies dynamic checkout URLs rather than inventing an MCC", () => {
    expect(parseQrMccPayload("https://pay.example/checkout/xyz")).toMatchObject({ type: "dynamic-url", status: "dynamic", mcc: undefined });
  });

  test("includes common Indian exclusion and search mappings", () => {
    expect(INDIAN_MCC_CODES.length).toBeGreaterThanOrEqual(80);
    expect(INDIAN_MCC_CODES.length).toBeLessThanOrEqual(120);
    expect(getMccByCode("4900").risk).toBe("excluded");
    expect(getMccByCode("5542").risk).toBe("surcharge");
    ["5172", "5983", "4511", "6513", "9311", "9399", "9222", "6300", "5960", "8211", "8220", "8299", "6540", "6012", "6051", "5944", "4111", "4112", "4784", "5411", "5812", "5814", "5311", "5651", "5691", "5732", "4722", "7011", "4814", "5912", "8011", "8062"].forEach((code) => expect(getMccByCode(code)).not.toBeNull());
    expect(searchMccCodes("IRCTC").map((item) => item.code)).toContain("4112");
    expect(searchMccCodes("grocery").map((item) => item.code)).toContain("5411");
  });
});

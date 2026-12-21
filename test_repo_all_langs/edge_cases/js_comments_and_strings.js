// Tests regex parser false positives in comments & strings
// import 'fake-commented-module';
/* require('fake-block-comment') */
const snippet = "class FakeInString {} function fakeFnInString() {}";

export class RealJsClass {
  realMethod() {
    return snippet;
  }
}

export function realJsFunc() {
  return new RealJsClass();
}

export const arrowWithParamTypeTrap = (a) => a + 1;

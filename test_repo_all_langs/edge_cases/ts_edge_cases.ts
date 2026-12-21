// Tests ts_ast_parser missing `export default` and comment false positives
// import 'fake-ts-comment';
export default class DefaultExportedService {
  run() {
    return true;
  }
}

export default function defaultExportedHelper(x: number): number {
  return x * 2;
}

export const typedArrow = (name: string): string => `hi ${name}`;

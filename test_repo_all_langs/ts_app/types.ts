export enum Role {
  Admin = 'ADMIN',
  Member = 'MEMBER',
}

export interface User {
  id: string;
  email: string;
  role: Role;
}

export interface AuthToken {
  token: string;
  expiresAt: number;
}

export function isAdmin(user: User): boolean {
  return user.role === Role.Admin;
}

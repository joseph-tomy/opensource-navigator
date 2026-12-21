<?php

use App\Services\Logger as AppLogger;
require_once 'Contracts.php';
include 'helpers.php';

class AuthManager implements AuthContract
{
    use Timestampable;

    public function login(string $email, string $password): bool
    {
        $clean = sanitize_email($email);
        $token = self::generateToken($clean);
        return !empty($password) && !empty($token);
    }

    private static function generateToken(string $seed): string
    {
        return hash('sha256', $seed);
    }
}

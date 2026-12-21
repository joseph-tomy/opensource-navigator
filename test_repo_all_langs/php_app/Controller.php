<?php

require_once 'AuthManager.php';
require_once 'Contracts.php';
include_once 'helpers.php';

class AuthController
{
    private AuthManager $manager;

    public function __construct(AuthManager $manager)
    {
        $this->manager = $manager;
    }

    public function handleLogin(string $email, string $password): array
    {
        $clean = sanitize_email($email);
        $ok = $this->manager->login($clean, $password);
        return format_response($ok, $ok ? 'Authenticated' : 'Denied');
    }
}

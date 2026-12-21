<?php

interface AuthContract
{
    public function login(string $email, string $password): bool;
}

trait Timestampable
{
    public function currentTimestamp(): int
    {
        return time();
    }
}

function format_response(bool $ok, string $message): array
{
    return ['ok' => $ok, 'message' => $message];
}

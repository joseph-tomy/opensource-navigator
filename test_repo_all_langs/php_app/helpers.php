<?php

function sanitize_email(string $email): string
{
    return strtolower(trim($email));
}

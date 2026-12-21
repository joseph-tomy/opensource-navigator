<?php

require_once 'AuthManager.php';
require_once 'Controller.php';

function bootstrap_php_app(): AuthController
{
    $manager = new AuthManager();
    return new AuthController($manager);
}

<?php
// Tests comment false positives & PHP trait `use` mistaken for import
// use Fake\Commented\ClassName;
// require_once 'nonexistent_comment.php';

trait LoggableTrait
{
    public function logMsg(string $m): string
    {
        return $m;
    }
}

abstract class AbstractWorker
{
    use LoggableTrait;

    abstract public function execute(): void;
}

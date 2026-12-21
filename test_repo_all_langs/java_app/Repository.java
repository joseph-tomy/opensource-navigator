package java_app;

import java.util.List;

public enum Status {
    ACTIVE,
    DISABLED
}

public interface Repository {
    List<String> findAll();
}

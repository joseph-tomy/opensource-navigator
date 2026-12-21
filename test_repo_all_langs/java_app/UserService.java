package java_app;

import java.util.List;
import static java.util.Collections.emptyList;
import java_app.Repository;

public class UserService implements Repository {

    public List<String> findAll() {
        return emptyList();
    }

    public String getUserById(String id) {
        return "user:" + id;
    }

    private boolean saveUser(String username) {
        return username != null && !username.isEmpty();
    }
}

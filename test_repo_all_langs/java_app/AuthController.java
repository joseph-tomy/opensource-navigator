package java_app;

import java.util.List;
import java_app.Repository;
import java_app.UserService;

public class AuthController {

    private final Repository repository;
    private final UserService userService;

    public AuthController(Repository repository, UserService userService) {
        this.repository = repository;
        this.userService = userService;
    }

    public List<String> listUsers() {
        return repository.findAll();
    }

    public String inspectUser(String id) {
        return userService.getUserById(id);
    }
}

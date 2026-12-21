package java_app;

import java_app.AuthController;
import java_app.UserService;

public class Application {

    public static void main(String[] args) {
        UserService userService = new UserService();
        AuthController controller = new AuthController(userService, userService);
        System.out.println(controller.inspectUser("1"));
    }
}

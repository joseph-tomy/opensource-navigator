require_relative 'logger'
require_relative 'user'

class AuthService
  def initialize(user)
    @user = user
  end

  def login
    AppLogger.info("attempting login for #{@user.email}")
    @user.valid?
  end
end

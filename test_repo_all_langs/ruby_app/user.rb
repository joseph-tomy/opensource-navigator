require 'json'
require_relative 'logger'

class User
  attr_reader :name, :email

  def initialize(name, email)
    @name = name
    @email = email
  end

  def valid?
    !@email.to_s.empty?
  end

  def to_json_payload
    AppLogger.info("serializing #{@email}")
    JSON.generate({ name: @name, email: @email, valid: valid? })
  end
end

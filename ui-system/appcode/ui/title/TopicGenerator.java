package appcode.ui.title;

import com.rsc_games.velocity.sprite.Sprite;
import com.rsc_games.velocity.util.Transform;

public class TopicGenerator extends Sprite {

    public TopicGenerator(Transform transform, String name) {
        super(transform, name);
        //TODO Auto-generated constructor stub
    }

    @Override 
    protected void onInit() {
        for (String topic : getTopicsList()) {
            // TODO: generate buttons
            // fuck it i dont wanna do it
        }
    }
    
    // TODO: I need to hit the opencv endpoint and get a topics list.

    String[] getTopicsList() {
        return new String[0];
    }
}

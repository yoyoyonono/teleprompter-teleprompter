package appcode.ui.title;

import com.rsc_games.velocity.audio.AudioClip;
import com.rsc_games.velocity.sprite.ui.AnchorPoint;
import com.rsc_games.velocity.sprite.ui.UIButton;
import com.rsc_games.velocity.util.Transform;

public class BlankButton extends UIButton {
    AudioClip hover;

    public BlankButton(AnchorPoint anchor, Transform transform, String image, String hoverImage) {
        super(anchor, transform, "options btn", image, hoverImage);
        this.transform.setZOrder(10);
        this.hover = new AudioClip("./resources/title/menu-hover.wav", false);
    }

    @Override
    public void clicked() {
        throw new UnsupportedOperationException("Generic internal error.");
    }

    @Override
    public void onHover() {
        this.hover.play();
    }

    @Override
    public void onMouseLeave() {
        
    }
    
}
